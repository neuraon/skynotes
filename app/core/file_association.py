"""Best-effort per-user Windows registration for Skynotes .nt documents."""
import sys
from pathlib import Path


def register_nt_file_association(executable: str | None = None) -> tuple[bool, str]:
    """Register a Skynotes ProgID for Open With; do not replace another default."""
    if sys.platform != "win32":
        return False, "Automatic .nt registration is currently supported on Windows only."
    try:
        import winreg
        app_path = Path(executable or sys.executable).resolve()
        prog_id = "Neuraon.Skynotes.NTDocument"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{prog_id}") as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "Skynotes Document")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{prog_id}\DefaultIcon") as key:
            icon = Path(__file__).resolve().parents[1] / "ui" / "assets" / "skynotes-app-icon.ico"
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, f'"{icon}",0')
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{prog_id}\shell\open\command") as key:
            if getattr(sys, "frozen", False) or executable:
                command = f'"{app_path}" "%1"'
            else:
                entry_point = Path(sys.argv[0]).resolve()
                command = f'"{app_path}" "{entry_point}" "%1"'
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, command)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\.nt\OpenWithProgids") as key:
            winreg.SetValueEx(key, prog_id, 0, winreg.REG_NONE, b"")
        # Set the legacy per-user default only when unset or already ours.
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\.nt") as key:
            try:
                current, _ = winreg.QueryValueEx(key, "")
            except FileNotFoundError:
                current = ""
            if not current or current == prog_id:
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, prog_id)
        return True, "Skynotes is registered for .nt documents. Windows may still ask you to choose its default app."
    except (OSError, ImportError) as exc:
        return False, f"Windows could not register the .nt file type: {exc}"
