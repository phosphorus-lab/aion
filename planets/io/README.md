# Aion TCP I/O

Add the runtime and I/O planet to the consumer's `venus.toml`. The paths are relative to the consumer project.

```toml
[dependencies]
aion = "../aion"
tcp_io = "../aion/planets/io"
```

The planet's qualified import is `#aion::io;`. Use the dependency alias `#tcp_io;` when the same file also imports `#stdlib::io;`.

An operation handle keeps progress across polls. Pass a state to resume after a pending poll and a continuation that returns the runtime's next poll outcome.

```vita
#aion::aion;
#tcp_io;
#stdlib::bytes;

fn receive_header(stream: i64) {
    $read = tcp_io::read_exact(stream, 4);
    $states: bool[] = [];
    $outputs: Result<str, str>[] = [];
    aion::block_on(true, outputs, |state| {
        tcp_io::poll_read_exact(read, state, |result| {
            $header: Result<str, str> = result => {
                Result::Ok(data) => Result::Ok(bytes::to_hex(data)),
                Result::Err(message) => Result::Err(message),
            };
            aion::complete(header, states)
        }, outputs)
    })
}
```

`read_exact(stream, length)` completes with a packed byte buffer containing exactly `length` bytes. `write_all(stream, buffer)` completes with the total byte count. Each poll attempts at most one nonblocking syscall for up to 16 KiB. A would-block result parks the task for the appropriate socket readiness. Partial progress yields to the executor before attempting the next syscall. A short read ending at EOF reports `unexpected TCP EOF`. A zero-byte write on a nonempty remainder reports `TCP write made no progress`. The host reports socket errors separately. Empty operations complete without touching the socket.

The caller owns the stream and polls each handle from one task at a time. Cancellation leaves any consumed or written bytes in effect. A retained handle keeps its partial read chunks or write offset and can resume if the socket remains usable. Reads convert the collected wire data to a packed buffer on completion. The current Vita network host exchanges socket payloads as hex internally.

The [echo example](../../examples/echo/src/main.vita) uses `write_all` to echo binary data. The [loopback fixture](tests/transfer.vita) runs both peers over real TCP sockets. Run it from `planets/io/tests/` with `venus run transfer`.

Tokio keeps partial operation state in its futures and accounts for readiness polling against a cooperative budget. Aion keeps equivalent state in Vita records and limits work per executor turn. [Tokio read_exact](https://github.com/tokio-rs/tokio/blob/b53b2001ed2ccfd9b87e32a0c6da1a1eebdc80b8/tokio/src/io/util/read_exact.rs), [Tokio write_all](https://github.com/tokio-rs/tokio/blob/b53b2001ed2ccfd9b87e32a0c6da1a1eebdc80b8/tokio/src/io/util/write_all.rs), [Tokio TCP readiness](https://github.com/tokio-rs/tokio/blob/b53b2001ed2ccfd9b87e32a0c6da1a1eebdc80b8/tokio/src/net/tcp/stream.rs), [Tokio readiness registration](https://github.com/tokio-rs/tokio/blob/b53b2001ed2ccfd9b87e32a0c6da1a1eebdc80b8/tokio/src/runtime/io/registration.rs).
