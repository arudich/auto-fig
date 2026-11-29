"""Execute a frozen drawing matrix with bounded, isolated workers."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys
import time

from pilot import MODELS, ROOT, assigned_stage, for_turn, input_context, run


def write(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)


def cells(plan):
    bank = {row['id']: row for row in json.loads((ROOT / 'evaluation/engineering/prompts.json').read_bytes())}
    contracts = {}
    for arm, snapshot in plan.get('contractFiles', {}).items():
        raw = (ROOT / snapshot['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != snapshot['sha256']:
            raise ValueError(f'The frozen {arm} contract changed.')
        contracts[arm] = raw.decode()
    for index, ident in enumerate(plan['topics']):
        row = bank[ident]
        if assigned_stage(row) != plan['stage']:
            raise ValueError(f'{ident} is outside the declared split.')
        baseline = for_turn(input_context([], [], row['prompt']))
        variants = plan.get('comparisons', {}).get(ident)
        if variants:
            variants = variants[index % len(variants):] + variants[:index % len(variants)]
        else:
            default_arms = [plan['defaultArm']] if 'defaultArm' in plan else plan['arms']
            variants = [(plan['model'], condition) for condition in default_arms]
            if index % 2:
                variants.reverse()
        for model, condition in variants:
            addon = plan['arms'][condition]
            kind = plan.get('payloadKinds', {}).get(condition)
            contract = contracts.get(condition) or (addon if kind else baseline + ('\n' + addon if addon else ''))
            yield dict(row=row, model=model, condition=condition,
                       timeout=plan.get('modelTimeouts', {}).get(model, plan['timeoutSeconds']),
                       payloadKind=kind, contract=contract)


def result_path(folder, cell):
    return folder / f"{cell['row']['id']}--{cell['model']}--{cell['condition']}.json"


def close_missing(folder, cell, reason):
    path = result_path(folder, cell)
    report = json.loads(path.read_bytes()) if path.exists() else dict(
        id=cell['row']['id'], model=MODELS[cell['model']], condition=cell['condition'],
        prompt=cell['row']['prompt'], commands=[], bankStage=assigned_stage(cell['row']),
        instructionsSha256=cell.get('instructionsSha256') or hashlib.sha256(cell['contract'].encode()).hexdigest())
    if report.get('status') in (None, 'running'):
        write(path, dict(report, status='interrupted', error=reason))


def execute(folder, plan):
    schedule_file = folder / 'schedule.json'
    if schedule_file.exists():
        schedule = json.loads(schedule_file.read_bytes())
        if schedule['plan'] != plan:
            raise ValueError('The batch plan has changed. Use a new study directory.')
    else:
        planned = list(cells(plan))
        if len(planned) > plan.get('maxCalls', len(planned)):
            raise ValueError('The frozen matrix exceeds its call budget.')
        if len({result_path(folder, cell) for cell in planned}) != len(planned):
            raise ValueError('The frozen matrix repeats a cell.')
        instructions = {}
        for cell in planned:
            contract = cell.pop('contract')
            digest = hashlib.sha256(contract.encode()).hexdigest()
            cell['instructionsSha256'] = digest
            instructions[digest] = contract
        schedule = dict(plan=plan, cells=planned, instructions=instructions)
        write(schedule_file, schedule)
    pending = deque()
    for index, cell in enumerate(schedule['cells']):
        path = result_path(folder, cell)
        if not path.exists():
            pending.append((index, cell))
        elif json.loads(path.read_bytes()).get('status') == 'running':
            raise ValueError(f'Inspect the unresolved worker before resuming: {path.name}')
    if not pending and (folder / 'batch.json').exists():
        return
    active = {}
    stopped = None
    started = time.monotonic()
    try:
        while pending or active:
            while not stopped and pending and len(active) < plan['workers']:
                index, cell = pending.popleft()
                worker = subprocess.Popen([sys.executable, __file__, str(folder), '--worker', str(index)],
                                          start_new_session=True)
                active[worker] = cell
            for worker, cell in list(active.items()):
                code = worker.poll()
                if code is not None:
                    close_missing(folder, cell, f'Worker exited with status {code} before recording an outcome.')
                    error = json.loads(result_path(folder, cell).read_bytes()).get('error', '').lower()
                    if 'chatgpt plan usage limit' in error or 'http error 429' in error:
                        stopped = 'Provider reported a limit. Remaining cells were not started.'
                    del active[worker]
            if stopped and not active:
                break
            if active:
                time.sleep(.15)
    finally:
        for worker in active:
            if worker.poll() is None:
                worker.send_signal(signal.SIGINT)
        for worker, cell in active.items():
            try:
                worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                worker.kill()
                worker.wait()
            close_missing(folder, cell, 'The batch stopped before the worker recorded an outcome.')
        write(folder / 'batch.json', dict(workers=plan['workers'], wallSeconds=round(time.monotonic()-started, 3),
                                          stopped=stopped,
                                          attempts=[result_path(folder, c).name for c in schedule['cells']
                                                    if result_path(folder, c).exists()]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=lambda name: Path(name).resolve())
    parser.add_argument('--worker', type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    folder = args.folder
    if args.worker is not None:
        schedule = json.loads((folder / 'schedule.json').read_bytes())
        cell = schedule['cells'][args.worker]
        contract = cell.get('contract') or schedule['instructions'][cell['instructionsSha256']]
        run(cell['row'], cell['model'], cell['condition'], folder, cell['timeout'],
            contract_override=contract, panel_kind=cell.get('payloadKind'),
            capture_first=schedule['plan'].get('captureFirst', False))
        return
    plan = json.loads((folder / 'plan.json').read_bytes())
    if not 1 <= plan['workers'] <= 4 or plan['timeoutSeconds'] < 1:
        parser.error('Use 1–4 workers and a positive per-request deadline.')
    # Prevent another controller from taking the same batch while a worker owns a cell.
    from fcntl import flock, LOCK_EX, LOCK_NB
    with (folder / 'plan.json').open() as lock:
        flock(lock, LOCK_EX | LOCK_NB)
        execute(folder, plan)


if __name__ == '__main__':
    main()
