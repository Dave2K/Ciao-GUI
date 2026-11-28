#!/usr/bin/env python3
"""Configure CodeLLDB source paths for Rust workspaces opened through symlinks."""

import os
import shlex


def configure_source_map(debugger, command, result, internal_dict):
    """Map rustc's canonical workspace path back to VS Code's open workspace."""
    try:
        args = shlex.split(command)
        if len(args) != 1:
            raise ValueError("Expected exactly one VS Code workspace path.")

        workspace_path = os.path.abspath(args[0])
        compiler_path = os.path.realpath(workspace_path)

        if compiler_path != workspace_path:
            lldb_command = "settings set target.source-map {} {}".format(
                shlex.quote(compiler_path),
                shlex.quote(workspace_path),
            )
            debugger.HandleCommand(lldb_command)
            result.PutCString(
                "Rust source map configured: {} -> {}".format(
                    compiler_path, workspace_path
                )
            )
        else:
            result.PutCString(
                "Rust source map not needed: workspace path is already canonical."
            )
    except Exception as error:
        result.SetError("Unable to configure Rust source map: {}".format(error))


def __lldb_init_module(debugger, internal_dict):
    debugger.HandleCommand(
        "command script add -f codelldb_source_map.configure_source_map "
        "ciao-gui-source-map"
    )
