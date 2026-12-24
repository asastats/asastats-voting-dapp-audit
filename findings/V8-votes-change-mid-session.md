# V8: Votes changed during a session apply unevenly

**Info** · a recorded design choice (D5) · attack: `test_weakness_V8_*`

> **Status 2026-12-24: accepted.** It is a recorded design choice. Since the Permission
> dApp's update the same day, the job that writes the boxes can't change votes; only its
> creator can, so a change during a session is a decision and not routine.

`votes` is read when a seat votes. If the Permission dApp changes it during a session:

- a seat that has already voted keeps the old value, unless it votes again;
- a seat whose votes drop to 0 keeps its ballot counted but **can't change it**.

So whether a change counts depends on when a governor votes. The simplest remedy is
not to change votes while a session is running: pause the job that writes the boxes,
or let it skip the `votes` part. The tally notes the differences.
