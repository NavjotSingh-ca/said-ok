# Draft report for Redis (redis-cli)

Where it would go: https://github.com/redis/redis/issues, not sent

**Title:** redis-cli -e has no effect when commands are read from standard input

**Version:** redis-cli 7.0.15 (Ubuntu 24.04, Debian 12) and 7.2.11 (Alpine 3.21)

**Steps:**

```
printf 'SET a 1\nSET b\nSET c 3\n' > commands.txt
redis-cli -e < commands.txt; echo $?
```

**What happens:** redis-cli prints `OK`, `ERR wrong number of arguments for 'set' command`, `OK`, and exits 0, with and without `-e`.

**What the documentation says:** The redis-cli page lists "-e: Return exit error code when command execution fails" (https://redis.io/docs/latest/develop/tools/cli/), and says the commands in the file "are executed consecutively by redis-cli as if they were typed by the user in interactive mode".

**Expected:** With `-e`, a non-zero exit when any command in the input failed.

**Why it matters:** scripts that load data with `redis-cli < file` check the exit code. The only way we found to catch the failed command is to keep the replies and search them for ERR.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
