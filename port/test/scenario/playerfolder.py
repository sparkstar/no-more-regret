#!/usr/bin/env python3
"""The player's folder (system/playerfolder.h), in the game CRUSADER_GAME
names: a fresh install (port/tools/install.py, with the sound effects,
without the movies) that no one can write to, a note in its SAVEGAME, and
REGRET_PLAYER_FOLDER naming a folder that is not there yet, in a folder
named in Hangul and with a space, as a Korean user's folder may be (a
Windows build's paths in wide characters).

- The first run makes the folder, says so, and fills it with the install's
  player's files (the note among them); it plays milestone 2's start
  (test/scenario/milestone2.py: the menu, NEW GAME, the walk and the shots)
  and saves the game in slot 1, in the folder.
- The second run finds the folder as it is, says nothing of it, starts a
  new game and loads slot 1: the Silencer is where the first run saved him.
- Neither run changes a file of the install.
- With the folder not writable either, the run ends before the game starts,
  saying it cannot write to the folder for its saves and settings (the
  exit code 3, no crash report).

The parts where no one can write are left out as root, whose writes go
through. Under wine (a Windows build's tests) the paths are the host's, on
drive Z:.

usage: playerfolder.py PROGRAM [--cd CD] [--keep DIR]
"""
import argparse, hashlib, os, shutil, stat, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'port/tools'))
import overlay  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import milestone2  # noqa: E402

MADE = 'the saves and the settings are kept in'
# The first run: milestone 2's walk and shots, then a save in slot 1.
SAVED = milestone2.WALK + '940 save 1\n941 quit\n'
# The second: the menu's NEW GAME, the mission, then slot 1's load.
LOADED = ''.join(line + '\n' for line in milestone2.WALK.splitlines() if int(line.split()[0]) < 690) + \
    '700 load 1\n800 quit\n'


def writable(path, on):
    """path and what it holds writable by its owner, or by no one."""
    for at, directories, files in os.walk(path):
        for name in [*directories, *files]:
            mode = os.lstat(Path(at) / name).st_mode
            os.chmod(Path(at) / name, mode | stat.S_IWUSR if on else mode & ~0o222)
    mode = os.stat(path).st_mode
    os.chmod(path, mode | stat.S_IWUSR if on else mode & ~0o222)


def digest(folder):
    """The names and bytes of what folder holds."""
    whole = hashlib.sha256()
    for path in sorted(p for p in folder.rglob('*') if p.is_file()):
        whole.update(str(path.relative_to(folder)).encode() + b'\0' + path.read_bytes())
    return whole.hexdigest()


def run(program, cd, install, player, target, script):
    """A run in install with the player's folder player: its exit code, its
    output and its last state line's fields (an empty list for none)."""
    target.mkdir(parents=True, exist_ok=True)
    (target / 'run.script').write_text(script.format(out=target))
    reports = target / 'reports'
    reports.mkdir(exist_ok=True)
    env = dict(os.environ, REGRET_SCRIPT=str(target / 'run.script'), CRUSADER_CD=str(cd),
               REGRET_STATE=str(target / 'state.txt'), REGRET_PLAYER_FOLDER=str(player),
               REGRET_CRASH_DIR=str(reports), REGRET_AUDIO_DRIVER='dummy')
    for unwanted in ('REGRET_SCREEN', 'REGRET_AUDIO', 'DISPLAY', 'WAYLAND_DISPLAY'):
        env.pop(unwanted, None)
    result = subprocess.run([str(program)], cwd=install, env=env, capture_output=True, encoding='latin-1', timeout=600)
    state = target / 'state.txt'
    lines = state.read_text().splitlines() if state.exists() else []
    last = lines[-1].split() if lines else []
    return result.returncode, result.stdout + result.stderr, last, list(reports.glob('*'))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('program', type=Path)
    ap.add_argument('--cd', type=Path, default=overlay.ORIGIN)
    ap.add_argument('--keep', type=Path, help='keep the install, the player\'s folder and the runs here')
    args = ap.parse_args()
    program, cd = args.program.resolve(), args.cd.resolve()
    failures = 0

    def check(ok, what, output=''):
        nonlocal failures
        if not ok:
            failures += 1
            print(f'MISMATCH playerfolder: {what}' + (f'\n{output[-3000:]}' if output else ''))

    if hasattr(os, 'geteuid') and os.geteuid() == 0:
        print('playerfolder: as root, whose writes go through: left out')
        sys.exit(0)
    with tempfile.TemporaryDirectory(prefix='port-playerfolder') as temporary:
        work = Path(temporary)
        install, player = work / 'install', work / '\uc138\uc774\ube0c \ud3f4\ub354' / 'player'
        subprocess.run([sys.executable, str(ROOT / 'port/tools/install.py'), str(install), '--cd', str(cd), '--sound',
                        '--no-movies'], check=True, capture_output=True)
        (install / 'SAVEGAME' / 'NOTE.TXT').write_text('the game folder\'s\n')
        installed = digest(install)
        writable(install, False)
        try:
            code, output, saved, reports = run(program, cd, install, player, work / 'first', SAVED)
            check(code == 0, f'the first run: the exit code {code}', output)
            check(MADE in output, 'the first run: no word of the folder made', output)
            check((player / 'SAVEGAME' / 'NOTE.TXT').is_file(), 'the first run: the install\'s SAVEGAME not copied')
            check((player / 'crusader.cfg').is_file(), 'the first run: crusader.cfg not copied')
            saves = [p.name for p in (player / 'SAVEGAME').iterdir() if p.name.upper().startswith('SAVEGAME.')]
            check(len(saves) == 1, f'the first run: the saves in the folder: {saves}')
            check(not list(player.glob('FHACK*')), 'the first run: the FILES= check\'s files left')
            check(digest(install) == installed, 'the first run changed the install')

            code, output, loaded, reports = run(program, cd, install, player, work / 'second', LOADED)
            check(code == 0, f'the second run: the exit code {code}', output)
            check(MADE not in output, 'the second run made the folder again', output)
            check(len(saved) > 7 and loaded[5:8] == saved[5:8],
                  f'the second run: the Silencer at {loaded[5:8]}, not where the first saved him ({saved[5:8]})')
            check(digest(install) == installed, 'the second run changed the install')

            writable(player, False)
            code, output, _, reports = run(program, cd, install, player, work / 'unwritable', SAVED)
            writable(player, True)
            check(code == 3, f'the folder not writable: the exit code {code}, not 3', output)
            check('cannot write to the folder for its saves and settings' in output,
                  'the folder not writable: not said', output)
            check(not reports, f'the folder not writable: a crash report {reports}')
        finally:
            writable(install, True)
        if args.keep:
            shutil.copytree(work, args.keep.resolve(), dirs_exist_ok=True)
    print(f'playerfolder: {overlay.GAME}, {failures} mismatches')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()
