from timeit import default_timer  # noqa
from timeit import timeit


class Benchmark:
    """Measure execution time of your code."""

    def __init__(self, targets, number, warmup_number=None, timer=None):
        """
        ``targets`` - a list of targets (callables) to be tested.

        ``number`` - how many times each target is executed.

        ``warmup_number`` - how many times each target is warmed up
        before the bechmark is measured.
        """
        self.targets = targets
        self.number = number
        self.warmup_number = warmup_number or max(int(number / 100), 10)
        if timer is not None:
            self.timer = timer
            self.bench = self.bench_timer

    def bench(self, number):
        for target in self.targets:
            yield (target.__name__, timeit(target, number=number))

    def bench_timer(self, number):
        for target in self.targets:
            self.timer.start()
            timeit(target, number=number)
            self.timer.stop()
            yield (target.__name__, self.timer.timing)

    def run(self):
        # warm up
        list(self.bench(self.warmup_number))
        # run
        return self.bench(self.number)

    def report(self, name=None, baselines=None):
        baselines = baselines or {}
        print(f"{name or 'noname'}: {len(self.targets)} x {self.number}")
        print("baseline throughput change target")
        base = None
        for target_name, result in self.run():
            if not result:
                print("     - %      - rps    - % " + target_name)
                continue
            if base is None:
                base = result
            base_relative = round(base / result, 3)
            rps = round(self.number / result, 1)
            previous_relative = baselines.get(target_name, base_relative)
            delta = base_relative / previous_relative - 1.0
            print(
                f"{base_relative * 100:7.1f}% {rps:7.0f}rps "
                f"{delta * 100:+5.1f}% {target_name}"
            )


class Timer:
    """Intercept a call to given method in order to compute
    timing.
    """

    def __init__(self, target, name):
        assert hasattr(target, name)
        assert callable(getattr(target, name))
        self.target = target
        self.name = name

    def start(self):
        self.timing = 0.0
        self.saved = saved = getattr(self.target, self.name)

        def timing_wrapper(*args, **kwargs):
            t0 = default_timer()
            result = saved(*args, **kwargs)
            t1 = default_timer()
            self.timing += t1 - t0
            return result

        setattr(self.target, self.name, timing_wrapper)

    def stop(self):
        setattr(self.target, self.name, self.saved)
