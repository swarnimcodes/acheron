#!/usr/bin/env python3
"""Runs fixed scenes under each configuration of acheron and writes a report.

    bench/run.py              on a text console: the real screen, which is what counts
    bench/run.py --headless   on a hidden display: finds bugs and compares costs only
    bench/run.py --quick      one short run of each, to see that it all works

Do not touch the keyboard or touchpad while it runs on a real screen: they reach the scene.
Super+Shift+E stops the whole benchmark.

A configuration is a name and the environment that makes it: --config name:VAR=VALUE,VAR=VALUE
(repeatable), or --switch VAR=a,b (repeatable) for every combination of the switches.
"""
import argparse
import collections
import datetime
import glob
import itertools
import os
import random
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_CONFIGS = [
    'own-gl:',
    'own-late-off:ACHERON_LATE=off',
    'own-vulkan:WLR_RENDERER=vulkan',
    'wlroots-gles2:ACHERON_SCENE=wlroots,WLR_RENDERER=gles2',
    'wlroots-vulkan:ACHERON_SCENE=wlroots,WLR_RENDERER=vulkan',
    'river:COMPOSITOR=river',
]
# river with the window manager it is used with here, matching acheron's looks, with nothing
# else started: no bar, tray or notifications.
RIVER_CONFIG = 'gaps 8\nborder_width 2\nbar false\nnotifications false\n'
# The variables a configuration may set; cleared first so that the caller's do not leak in.
SWITCHES = ['ACHERON_SCENE', 'WLR_RENDERER', 'COMPOSITOR', 'RADIUS', 'ACHERON_LATE']
CONFIG = 'mod super\ngap 8\nborder 2\ncorner_radius 10\n'
WARMUP = 3.0

# Key codes and modifier bits, as test/drive.py takes them.
ENTER, BACKSPACE, SPACE, E = 28, 14, 57, 18
LETTERS = [30, 31, 32, 33, 34, 35, 36, 37, 38]
SHIFT, SUPER = 1, 64

VIDEO = "mpv --no-config --no-audio --really-quiet {} 'av://lavfi:testsrc2=size=1280x720:rate=60'"


def shell_client(script):
    return "foot sh -c '%s'" % script


def idle_scene(seconds):
    return [shell_client('sleep 600')], ['sleep %g' % seconds]


def typing_scene(seconds):
    lines, spent, n = [], 0.0, 0
    while spent < seconds:
        n += 1
        code = SPACE if n % 7 == 0 else ENTER if n % 40 == 0 else LETTERS[n % len(LETTERS)]
        lines += ['key %d' % code, 'sleep 0.03']
        spent += 0.15
    return [shell_client('cat >/dev/null')], lines


def scroll_scene(seconds):
    client = shell_client('i=0; while :; do i=$((i+1)); echo "line $i of the scrolling scene"; sleep 0.016; done')
    return [client], ['sleep %g' % seconds]


def video_scene(seconds):
    return [shell_client('sleep 600'), 'sleep 0.5; ' + VIDEO.format('')], ['sleep %g' % seconds]


def fullscreen_scene(seconds):
    return [VIDEO.format('--fs')], ['sleep %g' % seconds]


def windows_scene(seconds):
    printing = shell_client('while :; do date +%N; sleep 0.1; done')
    starts = ['sleep %g; %s' % (i * 0.2, printing) for i in range(6)]
    # Drag one window around for the whole time: Super and the left button.
    lines = ['move 900 300', 'mods %d' % SUPER, 'press left']
    spent, x, step = 0.0, 900, -40
    while spent < seconds:
        x += step
        if not 300 <= x <= 1000:
            step = -step
        lines += ['move %d %d' % (x, 200 + x % 300)]
        spent += 0.055
    lines += ['release left', 'mods 0']
    return starts, lines


def probe(mode):
    """The window of `bench/probe.py`; `OUT` stands for the run's folder."""
    return 'python3 -I %s/bench/probe.py %s 600 OUT/probe.txt' % (ROOT, mode)


def animate_scene(seconds):
    return [probe('animate')], ['sleep %g' % seconds]


def input_scene(seconds):
    # Keys at uneven times, so that they fall at every point between two refreshes.
    lines, spent, n = [], 0.0, 0
    while spent < seconds:
        n += 1
        wait = 0.02 + (n * 37 % 53) / 1000
        lines += ['key %d' % LETTERS[n % len(LETTERS)], 'sleep %g' % wait]
        spent += wait
    return [probe('input')], lines


def loaded_scene(seconds):
    printing = shell_client('while :; do date +%N; sleep 0.03; done')
    starts = [printing, 'sleep 0.2; ' + printing, 'sleep 0.4; ' + VIDEO.format(''), 'sleep 0.6; ' + probe('animate')]
    return starts, ['sleep %g' % seconds]


SCENES = collections.OrderedDict([
    ('idle', (idle_scene, 'one terminal, nothing happening')),
    ('typing', (typing_scene, 'typing into a terminal')),
    ('scroll', (scroll_scene, 'a terminal scrolling 60 times a second')),
    ('video', (video_scene, '60 fps video in a window, beside a terminal')),
    ('fullscreen', (fullscreen_scene, '60 fps video, fullscreen')),
    ('windows', (windows_scene, 'six busy terminals, one being dragged')),
    ('animate', (animate_scene, 'a window drawing every frame: how soon it is shown, and frames missed')),
    ('input', (input_scene, 'a window drawing on each key: from the key being sent to the screen')),
    ('loaded', (loaded_scene, 'the same as animate, beside a video and two busy terminals')),
])


# What a compositor logs while the one before it still has the screen.
SCREEN_BUSY = 'Could not take control of session'


def wait_for_group(pid):
    """Waits for every process of a group this run started, and ends any that linger."""
    for attempt in range(100):
        try:
            os.killpg(pid, 0 if attempt < 60 else signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            return
        time.sleep(0.1)


def screen_was_busy(out):
    logs = glob.glob(out + '/acheron.log') + glob.glob(out + '/phlegethon.log')
    return any(SCREEN_BUSY in open(path, errors='replace').read() for path in logs)


def run_when_free(args, scene, env_extra, out):
    """`run_once`, again after a pause if the screen had not been let go of yet."""
    for attempt in range(4):
        try:
            return run_once(args, scene, env_extra, out)
        except (RuntimeError, Aborted):
            if attempt == 3 or not screen_was_busy(out):
                raise
        print('  the screen was not free yet; trying again', flush=True)
        shutil.rmtree(out)
        time.sleep(3)


class Aborted(Exception):
    pass


def battery():
    """The power being drawn from the battery in watts, or None when not running on it."""
    for path in glob.glob('/sys/class/power_supply/BAT*'):
        try:
            if open(path + '/status').read().strip() != 'Discharging':
                return None
            if os.path.exists(path + '/power_now'):
                return int(open(path + '/power_now').read()) / 1e6
            current = int(open(path + '/current_now').read())
            return current * int(open(path + '/voltage_now').read()) / 1e12
        except (OSError, ValueError):
            return None
    return None


def marked(prefix):
    """Processes started by a benchmark run, known by the variable they all inherit."""
    wanted = ('ACHERON_BENCH=' + prefix).encode()
    found = []
    for path in glob.glob('/proc/[0-9]*/environ'):
        try:
            values = open(path, 'rb').read().split(b'\0')
        except OSError:
            continue
        if any(v.startswith(wanted) for v in values):
            found.append(int(path.split('/')[2]))
    return [p for p in found if p != os.getpid()]


def sweep(prefix):
    """Stops whatever a run left behind. A client can outlive its compositor and keep a core
    busy, which spoils every later figure."""
    for how in (signal.SIGTERM, signal.SIGKILL):
        left = marked(prefix)
        if not left:
            return
        for p in left:
            try:
                os.kill(p, how)
            except ProcessLookupError:
                pass
        time.sleep(0.5)
    if marked(prefix):
        sys.exit('cannot stop processes left by a run: %s' % marked(prefix))


def family(pid):
    """The process and its descendants that are part of the compositor, not its clients."""
    parents, names = {}, {}
    for path in glob.glob('/proc/[0-9]*/stat'):
        try:
            text = open(path).read()
        except OSError:
            continue
        other = int(path.split('/')[2])
        names[other] = text[text.index('(') + 1:text.rindex(')')]
        parents[other] = int(text[text.rindex(')') + 2:].split()[1])
    found = []
    for other in parents:
        up = other
        while up in parents and up != pid:
            up = parents[up]
        if up == pid and names[other] in ('acheron', 'river', 'phlegethon'):
            found.append(other)
    return found


def total(measure, pids):
    values = [measure(p) for p in pids]
    values = [v for v in values if v is not None]
    return sum(values) if values else None


def cpu_ns(pid):
    """Processor time used by every thread of the process."""
    total = 0
    for path in glob.glob('/proc/%d/task/*/schedstat' % pid):
        try:
            total += int(open(path).read().split()[0])
        except (OSError, ValueError, IndexError):
            pass
    return total


def gpu_ns(pid):
    """GPU time the kernel has counted for the process, or None if the driver does not say."""
    clients = {}
    for path in glob.glob('/proc/%d/fdinfo/*' % pid):
        try:
            fields = dict(line.split(':', 1) for line in open(path).read().splitlines() if ':' in line)
        except OSError:
            continue
        if 'drm-client-id' not in fields:
            continue
        busy = sum(int(v.split()[0]) for k, v in fields.items() if k.startswith('drm-engine-') and v.strip().endswith('ns'))
        clients[fields['drm-client-id'].strip()] = busy
    return sum(clients.values()) if clients else None


def memory_mb(pid):
    """The process's share of memory in use."""
    try:
        for line in open('/proc/%d/smaps_rollup' % pid):
            if line.startswith('Pss:'):
                return int(line.split()[1]) / 1024
    except OSError:
        pass
    return None


def sensor(name):
    """A reading of the graphics chip's: its clock in Hz, or the whole chip's power in uW."""
    for path in glob.glob('/sys/class/drm/card*/device/hwmon/*/' + name):
        try:
            return int(open(path).read())
        except (OSError, ValueError):
            pass
    return None


def marks(path):
    try:
        return [int(line) for line in open(path).read().split()]
    except (OSError, ValueError):
        return []


def percentile(values, fraction):
    if not values:
        return None
    values = sorted(values)
    return values[min(len(values) - 1, int(fraction * len(values)))]


def run_once(args, scene, env_extra, out):
    """One acheron, one scene, measured between the two marks. Returns the figures."""
    os.makedirs(out)
    starts, body = SCENES[scene][0](args.seconds)
    life = WARMUP + args.seconds + 2
    starts = [s.replace(' 600 OUT/', ' %g %s/' % (life, out)) for s in starts]
    probed = any('probe.py' in s for s in starts)
    if probed:
        body = body + ['sleep 3.5']
    stamp = "run python3 -c 'import time; print(time.monotonic_ns())' >> %s/marks" % out
    tail = ['sleep 3.5'] if probed else []
    body = body[:-1] if probed else body
    script = ['sleep %g' % WARMUP, stamp] + body + [stamp] + tail + ['shot %s/screen.png' % out,
                                                              'mods %d' % (SUPER | SHIFT), 'key %d' % E, 'mods 0']
    open(out + '/script', 'w').write('\n'.join(script) + '\n')
    # `RADIUS` in a configuration sets acheron's corner radius; 0 is square, as river has them.
    open(out + '/config', 'w').write(CONFIG.replace('corner_radius 10', 'corner_radius ' + env_extra.get('RADIUS', '10')))

    env = {k: v for k, v in os.environ.items() if k not in SWITCHES}
    env.update(ACHERON_CONFIG=out + '/config', ACHERON_BENCH=out + '/frames.csv', TERMINAL='foot')
    if args.headless:
        env.pop('WAYLAND_DISPLAY', None)
        env.pop('DISPLAY', None)
        env.update(WLR_BACKENDS='headless', WLR_LIBINPUT_NO_DEVICES='1')
    env.update(env_extra)

    driver = 'sleep 1.5; python3 -I %s/test/drive.py %s/script >%s/drive.log 2>&1' % (ROOT, out, out)
    river = env.pop('COMPOSITOR', '') == 'river'
    private = None
    if river:
        # Its own runtime folder and message bus: phlegethon tells the services it can reach
        # where the display is, and those must not be the running session's.
        private = tempfile.mkdtemp(prefix='bench-')
        os.makedirs(private + '/config/phlegethon')
        open(private + '/config/phlegethon/config', 'w').write(RIVER_CONFIG)
        env.update(XDG_RUNTIME_DIR=private, XDG_CONFIG_HOME=private + '/config')
        env.pop('DBUS_SESSION_BUS_ADDRESS', None)
        lines = ['phlegethon >%s/phlegethon.log 2>&1 &' % out, 'sleep 0.5']
        lines += ['( %s ) &' % start for start in starts + [driver]] + ['wait']
        open(out + '/river.sh', 'w').write('\n'.join(lines) + '\n')
        command = ['dbus-run-session', '--', 'river', '-c', 'exec sh %s/river.sh' % out]
    else:
        command = [args.binary]
        for start in starts + [driver]:
            command += ['--start', start]

    samples, watts, chip, clock, memory = {}, [], [], [], []
    with open(out + '/acheron.log', 'w') as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=log, start_new_session=True)
        deadline = time.monotonic() + args.seconds * 2 + 40
        try:
            while process.poll() is None:
                if time.monotonic() > deadline:
                    raise RuntimeError('%s: the compositor did not finish; see %s/acheron.log' % (scene, out))
                seen = len(marks(out + '/marks'))
                pids = family(process.pid) if seen else []
                if seen >= 1 and 'start' not in samples:
                    samples['start'] = (total(cpu_ns, pids), total(gpu_ns, pids))
                if seen >= 2 and 'end' not in samples:
                    samples['end'] = (total(cpu_ns, pids), total(gpu_ns, pids))
                    # river does not quit on acheron's key; stop it once the screenshot is taken.
                    if river:
                        time.sleep(5.5 if probed else 2.0)
                        break
                if seen == 1:
                    watts.append(battery())
                    chip.append(sensor('power1_input'))
                    clock.append(sensor('freq1_input'))
                    memory.append(total(memory_mb, pids))
                time.sleep(0.05)
        finally:
            # The whole group, which this run started: the compositor and its clients.
            if process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                    process.wait(5)
                except (ProcessLookupError, subprocess.TimeoutExpired):
                    pass
            if river:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                shutil.rmtree(private, ignore_errors=True)
            process.poll()
            wait_for_group(process.pid)
            sweep(out + '/')
            # The session lets go of the screen a little after its holder has gone.
            if not args.headless:
                time.sleep(1.0)

    log_text = open(out + '/acheron.log', errors='replace').read()
    if not river and process.returncode != 0:
        raise RuntimeError('%s: acheron ended with %d; see %s/acheron.log' % (scene, process.returncode, out))
    edges = marks(out + '/marks')
    if len(edges) < 2 or 'end' not in samples:
        raise Aborted('%s ended before its time was up' % scene)
    result = figures(out, edges, samples, watts, log_text)
    mean = lambda values: statistics.mean(v for v in values if v is not None) if any(v is not None for v in values) else None
    result['chip'] = mean(chip) and mean(chip) / 1e6
    result['mhz'] = mean(clock) and mean(clock) / 1e6
    result['memory'] = mean(memory)
    # Busy time depends on the clock, which the power saving changes; cycles much less so.
    result['cycles'] = None if result['gpu'] is None or result['mhz'] is None else result['gpu'] * result['mhz'] / 1000
    return result


def probe_figures(out, begin, end):
    """What the probe saw between the marks, the same for any compositor."""
    empty = {'seen': None, 'seen99': None, 'typed': None, 'typed99': None, 'rate': None, 'unshown': None}
    try:
        rows = [[int(v) for v in line.split()] for line in open(out + '/probe.txt')]
    except (OSError, ValueError):
        return empty
    rows = [r for r in rows if begin <= r[0] <= end]
    shown = [r for r in rows if r[1]]
    delay = [(r[1] - r[0]) / 1e6 for r in shown]
    typed = [(r[1] - r[2]) / 1e6 for r in shown if r[2]]
    return {'seen': percentile(delay, 0.5), 'seen99': percentile(delay, 0.99),
            'typed': percentile(typed, 0.5), 'typed99': percentile(typed, 0.99),
            'rate': len(shown) / ((end - begin) / 1e9),
            # Drawn by the window and replaced before it could be shown: wasted work.
            'unshown': 100 * (len(rows) - len(shown)) / len(rows) if rows else None}


def figures(out, edges, samples, watts, log_text):
    begin, end = edges[0], edges[1]
    seconds = (end - begin) / 1e9
    rows = []
    # river records nothing frame by frame.
    recorded = os.path.exists(out + '/frames.csv')
    with open(out + '/frames.csv' if recorded else os.devnull) as frames:
        next(frames, None)
        for line in frames:
            row = [int(v) for v in line.split(',')]
            if begin <= row[0] <= end:
                rows.append(row)
    shown = [r for r in rows if r[1]]
    work = [(r[2] - r[3]) / 1e6 for r in rows]
    delay = [(r[1] - r[0]) / 1e6 for r in shown if r[1] >= r[0]]
    # Late: not on screen within one and a half refreshes of being handed over.
    late = sum(1 for r in shown if r[5] and r[1] - r[0] > 1.5e12 / r[5]) + len(rows) - len(shown)
    cpu = (samples['end'][0] - samples['start'][0]) / 1e9 / seconds * 100
    gpu_start, gpu_end = samples['start'][1], samples['end'][1]
    watts = [w for w in watts if w is not None]
    seen = probe_figures(out, begin, end)
    return {
        **seen,
        'fps': len(shown) / seconds if recorded else None,
        'work': percentile(work, 0.5),
        'work99': percentile(work, 0.99),
        'wait': percentile([r[3] / 1e6 for r in rows], 0.5),
        'delay': percentile(delay, 0.5),
        'delay99': percentile(delay, 0.99),
        'late': late / seconds if recorded else None,
        'cpu': cpu,
        'gpu': None if gpu_start is None or gpu_end is None else (gpu_end - gpu_start) / 1e6 / seconds,
        'watts': statistics.mean(watts) if watts else None,
        'ours': sum(r[4] for r in rows) / len(rows) if rows else None,
        # Frames that were put off until just before the refresh.
        'put_off': 100 * sum(1 for r in rows if len(r) > 6 and r[6]) / len(rows) if rows else None,
        'hz': rows[0][5] / 1000 if rows else None,
        'fell_back': sorted(set(line for line in log_text.splitlines() if 'wlroots is drawing' in line)),
    }


COLUMNS = [
    ('typed', 'key to screen ms', 2), ('typed99', 'key p99', 2), ('seen', 'draw to screen ms', 2), ('seen99', 'draw p99', 2),
    ('rate', 'probe frames/s', 1), ('unshown', 'unshown %', 0), ('fps', 'frames/s', 1), ('late', 'late/s', 2), ('delay', 'delay ms', 2), ('delay99', 'delay p99', 2), ('put_off', 'put off %', 0),
    ('work', 'CPU ms/frame', 2), ('work99', 'CPU p99', 2), ('wait', 'wait ms', 2),
    ('cpu', 'CPU %', 1), ('gpu', 'GPU ms/s', 1), ('mhz', 'GPU MHz', 0), ('cycles', 'GPU Mcycles/s', 1),
    ('memory', 'memory MB', 1), ('chip', 'chip W', 2), ('watts', 'watts', 2),
]
# In order of importance. Lower is better for each.
JUDGED = [('typed', 0.3), ('typed99', 1.0), ('seen', 0.3), ('seen99', 1.0), ('late', 0.2), ('delay99', 0.5), ('watts', 0.3), ('cycles', 1.0), ('cpu', 0.3), ('memory', 3.0)]


def middle(runs, key):
    values = [r[key] for r in runs if r[key] is not None]
    if not values:
        return None, None, None
    return statistics.median(values), min(values), max(values)


def verdict(results, headless):
    """The configuration that wins on the first measure where the runs do not overlap."""
    left = list(results)
    reasons = []
    for key, floor in JUDGED:
        if headless and key in ('late', 'delay99', 'watts'):
            continue
        stats = {name: middle(results[name], key) for name in left}
        if any(s[0] is None for s in stats.values()):
            continue
        best = min(left, key=lambda n: stats[n][0])
        # Still in the running: within the noise of the best, or too close to matter.
        still = [n for n in left if stats[n][1] <= stats[best][2] or stats[n][0] - stats[best][0] <= floor]
        if len(still) < len(left):
            reasons.append(dict((k, label) for k, label, _ in COLUMNS)[key])
        left = still
        if len(left) == 1:
            break
    if len(left) == len(results):
        return 'No difference beyond the noise.'
    if len(left) == 1:
        return '**%s** is best, decided by %s.' % (left[0], ', then '.join(reasons))
    return 'Tied between %s after %s.' % (' and '.join('**%s**' % n for n in left), ', then '.join(reasons))


def report(args, configs, results, out):
    lines = ['# acheron benchmark, %s' % datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), '']
    hz = next((r['hz'] for scene in results.values() for runs in scene.values() for r in runs if r['hz']), None)
    lines += ['- Display: %s' % ('hidden (headless). Delay, late frames and power mean nothing here and are not judged.' if args.headless
                                 else 'real screen, %.0f Hz' % hz if hz else 'real screen'),
              '- %d run(s) of %g s for each scene and configuration; each cell is the median.' % (args.repeats, args.seconds)]
    on_battery = any(r['watts'] is not None for scene in results.values() for runs in scene.values() for r in runs)
    lines += ['- Power: %s' % ('the whole laptop, from the battery.' if on_battery else 'not measured (plugged in). Unplug to include it.')]
    lines += ['- "GPU ms/s" is time the GPU was busy, which grows when it slows its clock to save power. "GPU Mcycles/s" (busy time by average clock) allows for that, roughly.',
              '- "chip W" is what the graphics chip reports for the whole processor, everything running included.']
    if args.repeats == 1:
        lines += ['- **One run each: a difference may be nothing but noise.** Use three or more before deciding anything.']
    lines += ['- "delay" is from handing a frame over until it is on screen. "CPU ms/frame" leaves out waiting.', '']
    for name, env in configs.items():
        lines += ['- `%s`: %s' % (name, ' '.join('%s=%s' % kv for kv in env.items()) or 'defaults')]
    warnings = []
    for scene, by_config in results.items():
        lines += ['', '## %s: %s' % (scene, SCENES[scene][1]), '',
                  '| config | ' + ' | '.join(label for _, label, _ in COLUMNS) + ' |',
                  '|---' * (len(COLUMNS) + 1) + '|']
        for name, runs in by_config.items():
            cells = []
            for key, _, digits in COLUMNS:
                mid, low, high = middle(runs, key)
                cell = '-' if mid is None else '%.*f' % (digits, mid)
                if mid is not None and len(runs) > 1 and key in ('typed', 'typed99', 'seen', 'seen99', 'delay99', 'cycles', 'cpu', 'work', 'watts'):
                    cell += ' (%.*f–%.*f)' % (digits, low, digits, high)
                cells.append(cell)
            lines.append('| %s | %s |' % (name, ' | '.join(cells)))
            wanted_ours = 'ACHERON_SCENE' not in configs[name] and 'COMPOSITOR' not in configs[name]
            for run in runs:
                if wanted_ours and run['fell_back']:
                    warnings.append('%s / %s: our renderer drew only %.0f%% of frames. %s'
                                    % (scene, name, run['ours'] * 100, ' '.join(run['fell_back'])))
        lines += ['', verdict(by_config, args.headless)]
    if warnings:
        lines += ['', '## Warnings', ''] + ['- ' + w for w in sorted(set(warnings))]
    lines += ['', 'Screens at the end of each run are in `runs/*/screen.png`: look at them before trusting a winner.', '']
    open(out + '/report.md', 'w').write('\n'.join(lines))


def parse_configs(args):
    configs = collections.OrderedDict()
    if args.switch:
        choices = []
        for switch in args.switch:
            variable, values = switch.split('=', 1)
            choices.append([(variable, v) for v in values.split(',')])
        for combination in itertools.product(*choices):
            name = '+'.join(v or 'default' for _, v in combination)
            configs[name] = collections.OrderedDict((k, v) for k, v in combination if v)
    for entry in args.config or ([] if args.switch else DEFAULT_CONFIGS):
        name, _, settings = entry.partition(':')
        configs[name] = collections.OrderedDict(s.split('=', 1) for s in settings.split(',') if s)
    for env in configs.values():
        for variable in env:
            if variable not in SWITCHES:
                SWITCHES.append(variable)
    return configs


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--quick', action='store_true')
    parser.add_argument('--repeats', type=int)
    parser.add_argument('--seconds', type=float)
    parser.add_argument('--scene', action='append', choices=list(SCENES))
    parser.add_argument('--config', action='append')
    parser.add_argument('--switch', action='append')
    parser.add_argument('--binary', default=ROOT + '/acheron')
    parser.add_argument('--out')
    args = parser.parse_args()
    args.repeats = args.repeats or (1 if args.quick else 3)
    args.seconds = args.seconds or (4 if args.quick else 10)

    if not args.headless and (os.environ.get('WAYLAND_DISPLAY') or os.environ.get('DISPLAY')):
        sys.exit('This is inside a graphical session. Run it from a text console (Ctrl+Alt+F3), or pass --headless.')
    load = os.getloadavg()[0]
    if load > os.cpu_count() / 4:
        sys.exit('The machine is busy (load %.1f), which would spoil the figures. Find what is running '
                 'and try again in a few minutes.' % load)
    missing = [p for p in ('foot', 'mpv', 'grim') if not shutil.which(p)]
    if missing or not os.access(args.binary, os.X_OK):
        sys.exit('Missing: %s' % ', '.join(missing or [args.binary + ' (build it first)']))

    configs = parse_configs(args)
    if 'river' in configs and not shutil.which('phlegethon'):
        del configs['river']
    scenes = args.scene or list(SCENES)
    out = os.path.abspath(args.out or '%s/results/%s' % (HERE, datetime.datetime.now().strftime('%Y%m%d-%H%M%S')))
    os.makedirs(out + '/runs')
    results = collections.OrderedDict((s, collections.OrderedDict((c, []) for c in configs)) for s in scenes)
    total = len(scenes) * len(configs) * args.repeats
    done = 0
    failed = []
    print('%d runs, about %.0f minutes. Results: %s' % (total, total * (args.seconds + WARMUP + 4) / 60, out))
    try:
        # Every configuration once before any twice, in a shuffled order, so that the laptop
        # warming up does not count against whichever comes last.
        for repeat in range(args.repeats):
            round_ = [(s, c) for s in scenes for c in configs]
            random.shuffle(round_)
            for scene, name in round_:
                done += 1
                print('[%d/%d] %s, %s' % (done, total, scene, name), flush=True)
                run_out = '%s/runs/%s-%s-%d' % (out, scene, name, repeat + 1)
                try:
                    results[scene][name].append(run_when_free(args, scene, configs[name], run_out))
                except RuntimeError as why:
                    failed.append(str(why))
                    print('  failed: %s' % why, flush=True)
    except (Aborted, KeyboardInterrupt) as why:
        print('Stopped: %s. The report has what was finished.' % (why or 'interrupted'))
    for scene in list(results):
        results[scene] = collections.OrderedDict((c, r) for c, r in results[scene].items() if r)
        if not results[scene]:
            del results[scene]
    if results:
        report(args, configs, results, out)
        print('Report: %s/report.md' % out)
    if failed:
        sys.exit('%d run(s) failed and are not in the report:\n%s' % (len(failed), '\n'.join(failed)))


if __name__ == '__main__':
    main()
