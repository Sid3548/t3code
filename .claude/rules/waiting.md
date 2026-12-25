# Waiting

- Start any job expected to take over a minute with `run_in_background: true`. You are notified when it exits.
- Never hold the session with `sleep` or a polling loop. If a job is already detached, run one `until ...; do sleep 5; done` in the background.
- While it runs, do other independent work. If there is none, end the turn.
