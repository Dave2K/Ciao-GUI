//! Diagnostica del layout della schermata Ciao.

use crate::MainWindow;

pub(super) fn connect(window: &MainWindow) {
    // La geometria viene scritta nel terminale Linux durante il ridimensionamento.
    // I valori sono in pixel logici e gli offset sono relativi all'area interna del layout.
    window.on_report_ciao_layout(
        move |window_width,
              window_height,
              area_width,
              area_height,
              panel_width,
              panel_height,
              panel_x,
              panel_y| {
            if cfg!(target_os = "linux") {
                let left = panel_x;
                let right = area_width - panel_x - panel_width;
                let top = panel_y;
                let bottom = area_height - panel_y - panel_height;

                // Temporaneamente disattivato: le dimensioni della finestra sono ora
                // visualizzate direttamente nella testata ToDo durante i test.
                // logging::info(format_args!(
                // "LAYOUT CIAO | finestra={:.0}x{:.0} | area={:.0}x{:.0} | pannello={:.0}x{:.0} | offset=({:.0},{:.0}) | margini L/R={:.0}/{:.0} T/B={:.0}/{:.0}",
                // window_width,
                // window_height,
                // area_width,
                // area_height,
                // panel_width,
                // panel_height,
                // panel_x,
                // panel_y,
                // left,
                // right,
                // top,
                // bottom
                // ));
                let _ = (
                    window_width,
                    window_height,
                    area_width,
                    area_height,
                    panel_width,
                    panel_height,
                    panel_x,
                    panel_y,
                    left,
                    right,
                    top,
                    bottom,
                );
            }
        },
    );
}
