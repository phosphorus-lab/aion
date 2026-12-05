# Aion

Aion is a cooperative async runtime written in Vita for x86-64 Linux. Tasks share one executor thread. When all live tasks are waiting, the executor sleeps until the next timer or waits in Linux `poll(2)` for socket readiness.

## Getting started

Use Venus and [Vita with socket polling and nonblocking TCP](https://github.com/phosphorus-lab/vita/commit/514b6d9) or later. From another Venus project next to the Aion checkout, add the library with `venus add ../aion`, then import it with `#aion::aion;`.

This program waits ten milliseconds and prints `42`.

```vita
#aion::aion;
#stdlib::time;

fn main() {
    $types: i32[] = [];
    $answer = aion::block_on(0, types, |step: i32| {
        ? step == 0 {
            return aion::sleep(1, time::milliseconds(10), types);
        }
        aion::complete(42, types)
    });
    print(answer.unwrap());
}
```

Each call to the closure is one turn. The first turn records the state to resume with and a deadline. The next turn produces the output. The empty array supplies the generic element type. For multiple jobs, create an executor with `aion::runtime(state_types, output_types)`, call `spawn` for each initial state, then pass a dispatcher to `run`. Tasks in the same executor share a state type and an output type. An enum can represent several kinds of work.

## Optional planets

Add a planet as a local Venus dependency, for example `venus add ../aion/planets/time`. The root Aion library remains a separate dependency for applications that call the executor directly.

| Import | Facilities |
| --- | --- |
| [`#aion::io;`](planets/io/) | Nonblocking TCP operations that preserve progress across scheduler turns, including exact reads and complete writes. |
| [`#aion::sync;`](planets/sync/) | Bounded FIFO channels with backpressure, single-message channels, watches with per-receiver revisions and a FIFO counting semaphore. |
| [`#aion::task;`](planets/task/) | Spawn tasks into a group, wait for the next completion, and cancel the remaining group members. |
| [`#aion::time;`](planets/time/) | Monotonic deadlines, task timeouts and intervals with configurable missed ticks. |

Inside this checkout, examples and tests use aliases from the root `[workspace.members]` table. For example, the echo project declares:

```toml
[dependencies]
aion = { workspace = true }
tcp_io = { workspace = true }
```

The optional libraries use the `planets/venus.toml` workspace, where `aion` points to the root library. From `planets/`, `venus build --release` builds the core and optional libraries together. Core, planets, examples and tests use the root `build/debug/` and `build/release/` directories. Each profile keeps its cache in `incremental/`. Venus passes each planet’s dependency aliases to vitac during the build.

## Tasks and timers

| Operation | Behavior |
| --- | --- |
| `spawn(executor, state)` | Queue a task and return its handle. |
| `run(executor, poll)` | Drive tasks until the executor drains. The returned count includes successful completions. |
| `yield_task(next, output_types)` | Place the continuation at the back of the ready queue. |
| `sleep(next, duration_ns, output_types)` | Resume after a monotonic deadline. A nonpositive duration yields. |
| `wait_for(next, target)` | Resume when the target has finished, failed, or been cancelled. Read its outcome with `result(target)`. |
| `select(left_state, left_handle, right_state, right_handle)` | Resume once, in the state for a terminal handle. Both handles must belong to this executor. If both are ready, the executor alternates tie preference. The losing task keeps running. |
| `wait_for_until(ready, expired, target, deadline_ns)` | Resume in one of two states. A target already finished when checked wins over the deadline. |
| `signal()`, `version(signal)`, `notify(signal)`, `wait_signal(next, signal, version, output_types)` | Capture a generation before checking a resource, then park until it changes. This also observes a notification sent before registration. |
| `complete(value, state_types)` | Finish the current task with a value. |
| `result(handle)` | Inspect a task's current outcome. A pending task returns an error immediately. |
| `cancel(handle)` | Cancel a pending task. Repeated cancellation returns false. |
| `is_finished(handle)`, `pending(executor)` | Inspect task status and the number of live tasks. |

A callback keeps control until it returns a poll action. Use short turns for CPU work. A blocking syscall inside a callback blocks its peers. Cancelling a task stops future polls. The owner of an open socket still needs to close it.

A runtime awaiting only local signals needs another task to notify it. If no task, timer or socket can advance it, `run` returns an error and keeps the pending registrations. The caller can notify a signal or spawn another task and resume the same runtime.

## Socket readiness

Return `aion::wait_readable(next, socket, output_types)` or `aion::wait_writable(next, socket, output_types)` to park a task. The reactor waits on up to 1,024 registrations together, with the nearest timer as its timeout. It also checks for I/O after a bounded number of ready-task turns. A stale registration fails its own task.

Readiness is a snapshot. Use a nonblocking socket operation after waking, rearm on would-block, handle partial writes, and check for end of stream on reads. The [TCP echo example](examples/echo/) shows the loop for one connection.

## Bounded channels

`bounded_channel(capacity, item_types)` creates a typed, executor-local FIFO. `try_send` reports a full or closed channel, and `try_recv` reports an empty or closed one. Closing the channel rejects new sends and preserves buffered messages for draining. A zero-capacity channel never accepts a send. These operations return immediately.

## Building and testing

```sh
venus build --release
./tests/run.sh
./tests/run.sh --release
```

The integration suite runs as a separate Venus project that imports Aion. The transfer test runs both TCP peers in Vita over loopback. The echo executable is tested with a Python 3 client. Set `VENUS` and `VITAC` to select specific toolchain binaries.

The implementation adapts ideas from [Tokio 1.54.1](https://github.com/tokio-rs/tokio/tree/b53b2001ed2ccfd9b87e32a0c6da1a1eebdc80b8/tokio/src) to Vita. In particular, Aion's two-handle selection chooses between already spawned tasks. Tokio's [`select!`](https://github.com/tokio-rs/tokio/blob/b53b2001ed2ccfd9b87e32a0c6da1a1eebdc80b8/tokio/src/macros/select.rs) can poll arbitrary futures and randomizes the first branch by default.

This version uses explicit task states. Language-level `async`/`await`, work-stealing across threads, and asynchronous filesystem operations remain open work.
