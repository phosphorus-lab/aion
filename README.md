# Aion

Aion is a cooperative async runtime written in Vita for x86-64 Linux. Tasks share one executor thread. When all live tasks are waiting, the executor sleeps until the next timer or waits in Linux `poll(2)` for socket readiness.

## Getting started

Use Venus and [Vita with socket polling and nonblocking TCP](https://github.com/phosphorus-lab/vita/commit/514b6d9) or later. From another Venus project next to the Aion checkout, add the library with `venus add ../aion`, then import it with `#aion;`.

This program waits ten milliseconds and prints `42`.

```vita
#aion;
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

## Tasks and timers

| Operation | Behavior |
| --- | --- |
| `spawn(executor, state)` | Queue a task and return its handle. |
| `run(executor, poll)` | Drive tasks until the executor drains. The returned count includes successful completions. |
| `yield_task(next, output_types)` | Place the continuation at the back of the ready queue. |
| `sleep(next, duration_ns, output_types)` | Resume after a monotonic deadline. A nonpositive duration yields. |
| `wait_for(next, target)` | Resume when the target has finished, failed, or been cancelled. Read its outcome with `result(target)`. |
| `complete(value, state_types)` | Finish the current task with a value. |
| `result(handle)` | Inspect a task's current outcome. A pending task returns an error immediately. |
| `cancel(handle)` | Cancel a pending task. Repeated cancellation returns false. |
| `is_finished(handle)`, `pending(executor)` | Inspect task status and the number of live tasks. |

A callback keeps control until it returns a poll action. Use short turns for CPU work. A blocking syscall inside a callback blocks its peers. Cancelling a task stops future polls. The owner of an open socket still needs to close it.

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

The integration suite runs as a separate Venus project that imports Aion. Its network tests use local loopback sockets and a Python 3 client for the echo example. Set `VENUS` and `VITAC` to select specific toolchain binaries.

This version uses explicit task states. Language-level `async`/`await`, work-stealing across threads, and asynchronous filesystem operations remain open work.
