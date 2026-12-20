use std::{
    ffi::c_void,
    ptr,
    sync::atomic::{AtomicPtr, Ordering},
};

use jni::{JNIEnv, JavaVM, objects::JObject};

static CURRENT_ACTIVITY: AtomicPtr<c_void> = AtomicPtr::new(ptr::null_mut());

pub unsafe fn set_activity_ptr(activity: *mut c_void) {
    assert!(!activity.is_null(), "Android Activity reference must not be null");
    CURRENT_ACTIVITY.store(activity, Ordering::Release);
}

pub unsafe fn clear_activity_ptr(activity: *mut c_void) {
    let _ = CURRENT_ACTIVITY.compare_exchange(
        activity,
        ptr::null_mut(),
        Ordering::AcqRel,
        Ordering::Acquire,
    );
}

pub fn with_activity_inner<F, R>(f: F) -> jni::errors::Result<R>
where
    F: for<'a, 'b, 'c, 'd> FnOnce(&'a mut JNIEnv<'b>, &'c JObject<'d>) -> R,
{
    let android_context = ndk_context::android_context();

    // ndk-context conserva il JavaVM; su android-activity 0.6 il suo Context
    // è però Application. Quando disponibile, preferiamo l'Activity reale
    // registrata da android_main, necessaria per Fragment e Activity Result.
    let vm = unsafe { JavaVM::from_raw(android_context.vm().cast())? };
    let context_ptr = CURRENT_ACTIVITY.load(Ordering::Acquire);
    let context_ptr = if context_ptr.is_null() {
        android_context.context()
    } else {
        context_ptr
    };

    let context = unsafe { JObject::from_raw(context_ptr.cast()) };
    let mut env = vm.attach_current_thread_permanently()?;
    Ok(f(&mut env, &context))
}
