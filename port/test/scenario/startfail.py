#!/usr/bin/env python3
"""The game's start when its install fails it, in the game CRUSADER_GAME
names: in fresh installs (port/tools/install.py, with the sound effects,
without the movies) the script quits at its end, or the run ends with the
halt's message, which names the file's place on the host and the host's
reason, and the exit code 1; never with a crash.

- static\\typeflag.dat removed: a halt before the start got through
  (cruStarted). No Remorse's original went on with its shutdown and crashed
  in the fade to the start's palette.
- static\\gamepal.pal removed: a halt after it, before the start took its
  palette, which the shutdown does not fade to then.
- No Regret's FHACK0 a directory: its FILES= check halts, saying the file
  could not be made and why (the only way the port halts there).
- The install not writable (not as root, whose writes go through): the run
  ends before the game starts, saying it cannot write to the game's folder
  and what to do (the exit code 3, no crash report). With a player's folder
  the game plays there (playerfolder.py).

A halt's crash report (REGRET_CRASH_DIR) has its reason with the file's
place. Under wine (a Windows build's tests) the place is the host's, on
drive Z:.

usage: startfail.py PROGRAM [--cd CD] [--keep DIR]
"""
import argparse, os, shutil, stat, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'port/tools'))
import overlay  # noqa: E402

SCRIPT = '900 quit\n'


def entry(directory, name):
    """The entry of directory called name in any case."""
    for path in directory.iterdir():
        if path.name.upper() == name.upper():
            return path
    return directory / name


def writable(path, on):
    """path and what it holds writable by its owner, or by no one."""
    for at, directories, files in os.walk(path):
        for name in [*directories, *files]:
            mode = os.lstat(Path(at) / name).st_mode
            os.chmod(Path(at) / name, mode | stat.S_IWUSR if on else mode & ~0o222)
    mode = os.stat(path).st_mode
    os.chmod(path, mode | stat.S_IWUSR if on else mode & ~0o222)


def run(program, cd, work, name, prepare, halts):
    """The run in a fresh install that prepare changed: its exit code, its
    output and its crash reports' text. A run that halts ends at once, as
    C's exit (platform/host.h's hostExit), without giving back what the game
    holds, which PORT_RELEASE_CHECK would report: not checked then."""
    target = work / name
    install = target / 'install'
    subprocess.run([sys.executable, str(ROOT / 'port/tools/install.py'), str(install), '--cd', str(cd), '--sound',
                    '--no-movies'], check=True, capture_output=True)
    script = target / 'quit.script'
    script.write_text(SCRIPT)
    reports = target / 'reports'
    reports.mkdir()
    prepare(install)
    env = dict(os.environ, REGRET_SCRIPT=str(script), CRUSADER_CD=str(cd), REGRET_CRASH_DIR=str(reports),
               REGRET_AUDIO_DRIVER='dummy')
    for unwanted in ('REGRET_SCREEN', 'REGRET_AUDIO', 'REGRET_STATE', 'DISPLAY', 'WAYLAND_DISPLAY'):
        env.pop(unwanted, None)
    if halts:
        env.pop('PORT_RELEASE_CHECK', None)
    try:
        result = subprocess.run([str(program)], cwd=install, env=env, capture_output=True, encoding='latin-1',
                                timeout=600)
    finally:
        writable(install, True)
    texts = ''.join(path.read_text(encoding='latin-1') for path in sorted(reports.glob('*.log')))
    return result.returncode, result.stdout + result.stderr, texts


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('program', type=Path)
    ap.add_argument('--cd', type=Path, default=overlay.ORIGIN)
    ap.add_argument('--keep', type=Path, help='keep the installs, their outputs and reports here')
    args = ap.parse_args()
    program, cd = args.program.resolve(), args.cd.resolve()
    failures = 0

    def check(ok, what, output=''):
        nonlocal failures
        if not ok:
            failures += 1
            print(f'MISMATCH startfail: {what}' + (f'\n{output[-3000:]}' if output else ''))

    def removed(name):
        return lambda install: entry(entry(install, 'STATIC'), name).unlink()

    with tempfile.TemporaryDirectory(prefix='port-startfail') as temporary:
        work = Path(temporary)
        for name in ('typeflag.dat', 'gamepal.pal'):
            code, output, reports = run(program, cd, work, name, removed(name), True)
            check(code == 1, f'{name} removed: the exit code {code}, not the halt\'s 1', output)
            check(f'Unable to open file static\\{name}'.lower() in output.lower(),
                  f'{name} removed: no halt for it', output)
            check(f'{name}: No such file or directory'.lower() in output.lower(),
                  f'{name} removed: its place on the host and the reason not said', output)
            check(f'{name}: No such file or directory'.lower() in reports.lower(),
                  f'{name} removed: the crash report has not the place and the reason', reports)
        if overlay.GAME == 'regret':
            code, output, reports = run(program, cd, work, 'fhack', lambda install: (install / 'FHACK0').mkdir(),
                                        True)
            check(code == 1 and 'FILES=25' in output, f'FHACK0 a directory: the exit code {code}, not FILES='
                  '\'s halt', output)
            check('(FHACK0 could not be made: ' in output and 'FHACK0: Is a directory)' in output,
                  'FHACK0 a directory: FILES= without the file that could not be made and why', output)
        if not hasattr(os, 'geteuid') or os.geteuid() != 0:
            code, output, reports = run(program, cd, work, 'unwritable', lambda install: writable(install, False),
                                        True)
            check(code == 3, f'not writable: the exit code {code}, not 3', output)
            check('cannot write to the game\'s folder' in output and 'copy the game to a folder you can write to' in
                  output, 'not writable: not said, or not what to do', output)
            check(not reports, 'not writable: a crash report', reports)
        else:
            print('startfail: as root, the install not writable left out')
        if args.keep:
            shutil.copytree(work, args.keep.resolve(), dirs_exist_ok=True)
    print(f'startfail: {overlay.GAME}, {failures} mismatches')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()
