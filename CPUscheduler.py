from copy import deepcopy
ALPHA   = 0.65
QUANTUM = 3
ema_table = {}
def ml_predict(pid, default):
    return round(ema_table.get(pid, default), 2)
def ml_update(pid, actual):
    if pid in ema_table:
        ema_table[pid] = ALPHA * actual + (1 - ALPHA) * ema_table[pid]
    else:
        ema_table[pid] = float(actual)
def ml_accuracy(procs):
    errors = [abs(p['predicted'] - p['burst']) / p['burst'] * 100
              for p in procs if p.get('predicted') and p['burst']]
    return round(100 - sum(errors) / len(errors), 2) if errors else 0.0
def print_gantt(gantt):
    print("\n  Gantt Chart")
    top = "  "
    mid = "  |"
    bot = "  "
    times = "  " + str(gantt[0]['s'])
    for g in gantt:
        w    = (g['e'] - g['s']) * 2
        label = f"P{g['pid'] % 100}"
        pad  = w - len(label)
        top += "-" * (w + 1)
        mid += label.center(w) + "|"
        bot += "-" * (w + 1)
        times += str(g['e']).rjust(w + 1)
    print(top)
    print(mid)
    print(bot)
    print(times + "\n")
def print_table(procs, show_ml=False):
    header = f"  {'PID':<6}{'Name':<12}{'Arrival':>7}{'Burst':>6}{'Wait':>6}"
    if show_ml:
        header += f"{'Predicted':>11}{'Error%':>9}"
    header += f"{'Turnaround':>12}{'Response':>10}"
    print(header)
    print("  " + "-" * (len(header) - 2))
    for p in procs:
        row = f"  {p['pid']:<6}{p['name']:<12}{p['arrival']:>7}{p['burst']:>6}{p['wait']:>6}"
        if show_ml:
            err = abs(p['predicted'] - p['burst']) / p['burst'] * 100 if p.get('predicted') else 0
            row += f"{p['predicted']:>11.1f}{err:>8.1f}%"
        row += f"{p['turnaround']:>12}{p['response']:>10}"
        print(row)
def calc_metrics(procs):
    n      = len(procs)
    total  = max(p['finish'] for p in procs)
    busy   = sum(p['burst'] for p in procs)
    return {
        'avg_wait'   : round(sum(p['wait']        for p in procs) / n, 2),
        'avg_tat'    : round(sum(p['turnaround']   for p in procs) / n, 2),
        'avg_resp'   : round(sum(p['response']     for p in procs) / n, 2),
        'throughput' : round(n / total, 4),
        'cpu_util'   : round(busy / total * 100, 1),
    }
def print_metrics(m, algo, ml_acc=None):
    print(f"\n  [ {algo} — Performance Metrics ]")
    print(f"  {'Avg Waiting Time':<24}: {m['avg_wait']} ms")
    print(f"  {'Avg Turnaround Time':<24}: {m['avg_tat']} ms")
    print(f"  {'Avg Response Time':<24}: {m['avg_resp']} ms")
    print(f"  {'Throughput':<24}: {m['throughput']} proc/ms")
    print(f"  {'CPU Utilization':<24}: {m['cpu_util']}%")
    if ml_acc is not None:
        print(f"  {'ML Prediction Accuracy':<24}: {ml_acc}%")
def banner(title):
    print("\n\n" + "═" * 46)
    print(f"  {title}")
    print("═" * 46)
def fcfs(procs_in):
    procs = deepcopy(procs_in)
    procs.sort(key=lambda p: p['arrival'])
    gantt, time = [], 0
    for p in procs:
        time = max(time, p['arrival'])
        p['response'] = time - p['arrival']
        gantt.append({'pid': p['pid'], 's': time, 'e': time + p['burst']})
        time          += p['burst']
        p['finish']    = time
        p['turnaround']= time - p['arrival']
        p['wait']      = p['turnaround'] - p['burst']
    banner("ALGORITHM 1 : FCFS")
    print_gantt(gantt)
    print_table(procs)
    print_metrics(calc_metrics(procs), "FCFS")
    return procs
def sjf(procs_in):
    procs   = deepcopy(procs_in)
    gantt   = []
    done    = set()
    time    = 0
    while len(done) < len(procs):
        avail = [p for p in procs if p['pid'] not in done and p['arrival'] <= time]
        if not avail:
            time += 1
            continue
        p = min(avail, key=lambda x: x['burst'])
        p['response']  = time - p['arrival']
        gantt.append({'pid': p['pid'], 's': time, 'e': time + p['burst']})
        time           += p['burst']
        p['finish']     = time
        p['turnaround'] = time - p['arrival']
        p['wait']       = p['turnaround'] - p['burst']
        done.add(p['pid'])
    banner("ALGORITHM 2 : SJF (Non-Preemptive)")
    print_gantt(gantt)
    print_table(procs)
    print_metrics(calc_metrics(procs), "SJF")
    return procs
def srtf(procs_in):
    procs   = deepcopy(procs_in)
    for p in procs:
        p['rem']     = p['burst']
        p['started'] = False
    gantt = []
    time  = 0
    done  = set()
    while len(done) < len(procs):
        avail = [p for p in procs if p['arrival'] <= time and p['rem'] > 0]
        if not avail:
            time += 1
            continue
        p = min(avail, key=lambda x: x['rem'])
        if not p['started']:
            p['started']  = True
            p['response'] = time - p['arrival']
        if gantt and gantt[-1]['pid'] == p['pid']:
            gantt[-1]['e'] += 1
        else:
            gantt.append({'pid': p['pid'], 's': time, 'e': time + 1})
        p['rem'] -= 1
        time     += 1
        if p['rem'] == 0:
            p['finish']     = time
            p['turnaround'] = time - p['arrival']
            p['wait']       = p['turnaround'] - p['burst']
            done.add(p['pid'])
    banner("ALGORITHM 3 : SRTF (Preemptive SJF)")
    print_gantt(gantt)
    print_table(procs)
    print_metrics(calc_metrics(procs), "SRTF")
    return procs
def round_robin(procs_in):
    procs = deepcopy(procs_in)
    for p in procs:
        p['rem']     = p['burst']
        p['started'] = False
    procs.sort(key=lambda p: p['arrival'])
    gantt   = []
    queue   = []
    in_q    = set()
    time    = 0
    done    = set()
    idx     = 0
    while idx < len(procs) and procs[idx]['arrival'] == 0:
        queue.append(procs[idx])
        in_q.add(procs[idx]['pid'])
        idx += 1
    while len(done) < len(procs):
        if not queue:
            time = procs[idx]['arrival']
            while idx < len(procs) and procs[idx]['arrival'] <= time:
                if procs[idx]['pid'] not in in_q:
                    queue.append(procs[idx])
                    in_q.add(procs[idx]['pid'])
                idx += 1
        p = queue.pop(0)
        if not p['started']:
            p['started']  = True
            p['response'] = time - p['arrival']
        exec_t = min(QUANTUM, p['rem'])
        gantt.append({'pid': p['pid'], 's': time, 'e': time + exec_t})
        time    += exec_t
        p['rem'] -= exec_t
        while idx < len(procs) and procs[idx]['arrival'] <= time:
            if procs[idx]['pid'] not in in_q:
                queue.append(procs[idx])
                in_q.add(procs[idx]['pid'])
            idx += 1
        if p['rem'] == 0:
            p['finish']     = time
            p['turnaround'] = time - p['arrival']
            p['wait']       = p['turnaround'] - p['burst']
            done.add(p['pid'])
        else:
            queue.append(p)
    banner(f"ALGORITHM 4 : Round Robin  (quantum = {QUANTUM})")
    print_gantt(gantt)
    print_table(procs)
    print_metrics(calc_metrics(procs), "Round Robin")
    return procs
def ml_sjf(procs_in):
    procs = deepcopy(procs_in)
    default = sum(p['burst'] for p in procs) // len(procs)
    for p in procs:
        p['predicted'] = ml_predict(p['pid'], default)
    gantt = []
    done  = set()
    time  = 0
    while len(done) < len(procs):
        avail = [p for p in procs if p['pid'] not in done and p['arrival'] <= time]
        if not avail:
            time += 1
            continue
        p = min(avail, key=lambda x: x['predicted'])
        p['response']  = time - p['arrival']
        gantt.append({'pid': p['pid'], 's': time, 'e': time + p['burst']})
        time           += p['burst']          # actual burst for execution
        p['finish']     = time
        p['turnaround'] = time - p['arrival']
        p['wait']       = p['turnaround'] - p['burst']
        done.add(p['pid'])
        ml_update(p['pid'], p['burst'])
    acc = ml_accuracy(procs)
    banner("ALGORITHM 5 : ML-SJF  (EMA Prediction)")
    print_gantt(gantt)
    print_table(procs, show_ml=True)
    print_metrics(calc_metrics(procs), "ML-SJF", ml_acc=acc)

    # EMA model state
    print(f"\n  [ EMA Model State after this run  α = {ALPHA} ]")
    print(f"  {'PID':<8}{'Name':<14}{'Actual':>8}{'Predicted':>11}{'Next EMA':>11}")
    print("  " + "-" * 52)
    for p in procs:
        print(f"  {p['pid']:<8}{p['name']:<14}{p['burst']:>8}"
              f"{p['predicted']:>11.2f}{ema_table[p['pid']]:>11.2f}")
    return procs
def compare_all(procs):
    algos = [
        ("FCFS",     fcfs),
        ("SJF",      sjf),
        ("SRTF",     srtf),
        ("RR",       round_robin),
        ("ML-SJF",   ml_sjf),
    ]
    import io, sys
    results = []
    for name, fn in algos:
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        result = fn(procs)
        sys.stdout = old_stdout
        m = calc_metrics(result)
        results.append((name, m))
    print("\n\n" + "═" * 68)
    print("  ALGORITHM COMPARISON SUMMARY")
    print("═" * 68)
    print(f"  {'Algorithm':<12}{'Avg Wait':>10}{'Avg TAT':>10}"
          f"{'Avg Resp':>10}{'Throughput':>12}{'CPU Util':>10}")
    print("  " + "-" * 64)
    best_wait = min(r[1]['avg_wait'] for r in results)
    for name, m in results:
        marker = "  ← best wait" if m['avg_wait'] == best_wait else ""
        print(f"  {name:<12}{m['avg_wait']:>10}{m['avg_tat']:>10}"
              f"{m['avg_resp']:>10}{m['throughput']:>12}{m['cpu_util']:>9}%{marker}")
    print(f"\n  EMA Learning Rate (alpha) = {ALPHA}")
    print(f"  Round Robin Quantum       = {QUANTUM} units\n")
def main():
    print("╔═════════════════════════════════════════════════════════╗")
    print("║   INTELLIGENT CPU SCHEDULER WITH ML BURST PREDICTION    ║")
    print("║   FCFS | SJF | SRTF | Round Robin | ML-SJF (EMA)        ║")
    print("╚═════════════════════════════════════════════════════════╝\n")
    n = int(input("  Enter number of processes: "))
    procs = []
    print()
    for i in range(n):
        print(f"  --- Process {i+1} ---")
        name    = input(f"    Name       : ")
        arrival = int(input(f"    Arrival time: "))
        burst   = int(input(f"    Burst time  : "))
        procs.append({
            'pid'      : 1000 + i,
            'name'     : name,
            'arrival'  : arrival,
            'burst'    : burst,
            'predicted': 0.0,
            'wait'     : 0,
            'turnaround': 0,
            'response' : 0,
            'finish'   : 0,
        })
    pretrain = input("\n  Load prior run data for ML model? (y/n): ").lower()
    if pretrain == 'y':
        print("  Enter previous burst times for each process:")
        for p in procs:
            prior = int(input(f"    {p['name']} prior burst: "))
            ml_update(p['pid'], prior)
        print("  ML model seeded with prior history.\n")
    fcfs(procs)
    sjf(procs)
    srtf(procs)
    round_robin(procs)
    ml_sjf(procs)
    compare_all(procs)
if __name__ == "__main__":
    main()