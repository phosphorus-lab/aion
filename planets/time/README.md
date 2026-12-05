# Aion time

Add this planet to an existing Venus project with `venus add ../aion/planets/time`, adjusting the path to your Aion checkout. Import it with `#aion::time;`. Code that calls Aion runtime functions also needs a direct dependency on Aion and `#aion::aion;`.

All times and durations use signed 64-bit nanoseconds. `now_ns()` reads the monotonic clock. `deadline_after(duration_ns)` returns the current instant for a nonpositive duration and clamps overflow to the largest representable instant. Return `sleep_until(next, deadline, output_types)` from an Aion poll callback to resume at or after an absolute deadline.

## Intervals

`interval(period_ns)` makes its first tick available immediately. `interval_at(start_ns, period_ns)` uses the given start. Both return an error for a nonpositive period. The explicit start must be nonnegative.

Return `wait_tick(next, interval, output_types)` to park until the next deadline. After resuming, call `poll_tick(interval)` to consume the tick and obtain its scheduled timestamp. Calling `poll_tick` before the deadline returns a pending error and leaves the schedule intact. Registering a wait leaves the schedule intact as well, so cancelling the waiter leaves the tick available. Give each interval a single consumer.

The schedule advances by one period from the previous deadline unless the tick is more than 5 ms late and the configured policy changes that behavior. Set a policy with `set_missed_tick_behavior(interval, policy)`.

| Policy | Next deadline when a tick is more than 5 ms late |
| --- | --- |
| `burst()` (default) | Advance by one period. Subsequent polls can consume overdue ticks immediately. |
| `delay()` | Start a new schedule one period from the time the tick is consumed. |
| `skip()` | Resume at the first original schedule boundary strictly after the current time. |

`next_deadline(interval)` returns the currently scheduled instant. Interval deadlines clamp at the maximum representable time.

## Timeouts

Return `timeout(ready, expired, target, duration_ns)` or `timeout_at(ready, expired, target, deadline_ns)` from a poll callback. The target is a task handle from the same runtime. The runtime resumes the `ready` state if the target reaches a terminal state first, and the `expired` state if the deadline wins. A target already terminal when the runtime checks wins. Call `aion::result(target)` in the ready state to retrieve its output or task error.

Expiry leaves the spawned task live. For example, a controller can cancel work it owns on its expiry turn.

```vita
? work.step == 0 {
    $ready: Work = .{ step = 1 };
    $expired: Work = .{ step = 2 };
    return time::timeout(ready, expired, target, 10000000i64);
}
? work.step == 2 {
    aion::cancel(target);
}
```

The executor drains all live tasks. If the timeout expires and a task you own remains parked indefinitely, cancel it or arrange another wakeup. Timeouts are cooperative and take effect between task polls.

The interval and timeout behavior is adapted from [Tokio's time implementation](https://github.com/tokio-rs/tokio/tree/b53b2001ed2ccfd9b87e32a0c6da1a1eebdc80b8/tokio/src/time) for Vita's explicit task states.
