# Aion task sets

Add `task = "../aion/planets/task"` to the consumer's Venus dependencies and import `#aion::task;`. Use the same output type array that you pass to `aion::runtime`.

```vita
$set = task::join_set(executor, outputs);
$child = task::spawn(set, child_state);
```

A set tracks children it spawns on its bound runtime. The handle returned by `spawn` can also be queried or cancelled directly through Aion. `len` counts all unjoined children, including finished children. `try_join_next` removes the completed child with the earliest completion sequence and returns its result. Its outer `Result` reports set availability and its inner `Result` reports child success, failure, or cancellation.

From a separate collector task on the same runtime, call `task::wait_next(set, resume_state, done, outputs)`. The continuation receives the same nested result as `try_join_next` when a child is joined or the set is empty. When every remaining child is pending, the runtime parks the collector until its completion signal changes. The collector then checks the set again. Cancelling the parked collector leaves the tracked children available to join.

`abort_all` cancels each unfinished child and returns the number of newly cancelled children. Their cancellation results stay in the set until joined. Sets require an explicit `abort_all` when the caller wants to cancel outstanding work. Dropping a Vita handle leaves the tasks on the runtime.

Aion orders results using the runtime's completion sequence. It scans the set for the oldest finished child. The runtime-wide signal may also wake the collector when an untracked task completes. Tokio associates each tracked task with a notification entry and aborts outstanding entries on drop. [Tokio `JoinSet` source](https://github.com/tokio-rs/tokio/blob/b53b2001ed2ccfd9b87e32a0c6da1a1eebdc80b8/tokio/src/task/join_set.rs).
