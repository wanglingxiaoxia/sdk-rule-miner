from pathlib import Path
import tempfile,sys,json,subprocess
scan=Path(__file__).with_name('mine.py')
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'Example.kt'
    p.write_text('''class Example {
        fun first():String? { if (!ready()) { return null }; return "OK" }
        fun second():String? { if(!ready()) return null; return "OK" }
        fun allowed() { /* if(!ready()) return null */ }
        private fun helper():String? { if(!ready()) return null; return "OK" }
        fun another(){ if(!ready()) return }
    }
    class Other { fun other():String? { if(!ready()) return null; return "OK" } }
    ''')
    cmd=[sys.executable,str(scan),'--json',td]
    row,=json.loads(subprocess.check_output(cmd))['candidates']
    assert {x['method'] for x in row['matches']}=={'first','second'}
    assert {x['method'] for x in row['inspect']}=={'allowed','another'}
    p.write_text('class Broken { fun skip( }')
    assert subprocess.run(cmd,capture_output=True).returncode!=0
    print('OK: equivalent layout, comments, visibility, action, class scope, malformed Kotlin')
