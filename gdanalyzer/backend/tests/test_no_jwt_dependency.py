"""The backend must start and authenticate even when the PyJWT package is not installed."""
import subprocess, sys

def test_backend_imports_and_signs_tokens_without_pyjwt():
    code = ("import sys; sys.modules['jwt']=None\n"
            "import backend.main\n"
            "from backend.database import repository as r\n"
            "t=r.create_access_token(7); assert r.get_user_id_from_token(t)==7\n"
            "assert r.get_user_id_from_token(t[:-2]+'xx') is None\n"
            "assert t.count('.')==2\nprint('ok')")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-500:]
