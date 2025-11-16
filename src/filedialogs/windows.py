from pathlib import Path
from typing import Literal, Iterable

import win32con
import win32gui
from win32com.shell import shell, shellcon


def starter(
    mode: Literal["open", "save", "dir"] = "open",
    multiple: bool = False,
    confirm_overwrite: bool = True,
    initial_dir: str | Path = Path.home(),
    initial_file: str = "",
    file_filter_opts: str | Iterable[str] | dict = None,
    title: str = None,
):
    if mode == "dir":
        hwnd = win32gui.GetForegroundWindow()
        initial_pidl = shell.SHGetFolderLocation(hwnd, shellcon.CSIDL_DESKTOP, 0, 0)
        pidl, display_name, image_list = shell.SHBrowseForFolder(
            hwnd, initial_pidl, title, shellcon.ASSOCF_VERIFY, None, None
        )
        if pidl is not None:
            return Path(shell.SHGetPathFromIDListW(pidl))
        else:
            return None
    else:
        kwargs = dict()

        match mode:
            case "open":
                call = win32gui.GetOpenFileNameW
            case "save":
                call = win32gui.GetSaveFileNameW
                if confirm_overwrite:
                    kwargs["Flags"] = win32con.OFN_OVERWRITEPROMPT
            case _:
                raise ValueError(f"Invalid mode: {mode}")

        if initial_dir:
            kwargs["InitialDir"] = initial_dir

        if initial_file:
            kwargs["File"] = initial_file

        if title:
            kwargs["Title"] = title

        if file_filter_opts:
            if isinstance(file_filter_opts, str):
                kwargs["Filter"] = file_filter_opts + "\0" + file_filter_opts + "\0"
            elif isinstance(file_filter_opts, list):
                kwargs["Filter"] = str().join(
                    f + "\0" + ";".join(f.split(" ")) + "\0" for f in file_filter_opts
                )
            elif isinstance(file_filter_opts, dict):
                kwargs["Filter"] = str().join(
                    f + "\0" + file_filter_opts[f] + "\0"
                    if isinstance(file_filter_opts[f], str)
                    else f + "\0" + ";".join(file_filter_opts[f]) + "\0"
                    for f in file_filter_opts
                )
                
        # --- 🟢 FIX STARTS HERE ---
        # The key to fixing the 31-file limit is setting a large buffer for the 'File' parameter.
        if multiple:
            # Set a large buffer (e.g., 64KB) for the file string to hold many paths.
            # The structure is: "Directory\x00File1\x00File2\x00...\x00\x00"
            kwargs["File"] = '\x00' * 65536 
            kwargs["Flags"] = (
                win32con.OFN_ALLOWMULTISELECT
                | win32con.OFN_EXPLORER
                | kwargs.get("Flags", 0)
            )
        # --- 🟢 FIX ENDS HERE ---

        try:
            hwnd = win32gui.GetForegroundWindow()
            # The function uses the size of the 'File' string buffer passed in kwargs.
            r = call(hwndOwner=hwnd, **kwargs)[0]
        except Exception as e:
            # You might want to print e here for better debugging.
            r = None
        
        # print(r) # Removed the print for cleaner output
        if not r:
            return None
        elif multiple:
            # The split logic is correct for OFN_ALLOWMULTISELECT output
            if "\x00" in r:
                r = r.split("\x00")
                dirname = r[0]
                # Filter out the empty string at the end of the list
                return [Path(dirname, p) for p in r[1:] if p]
            else:
                # This handles the case where only one file was selected even with MULTISELECT flag
                return [Path(r)]
        else:
            return Path(r)
