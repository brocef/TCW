## Internal

- The end-to-end tests start their servers through `web/e2e/server.ts`, on a free port (`--port 0`), and take the address from the output of the process they started (TCW-129). They used fixed ports and accepted any program that answered there, such as a server left over from another run. Two runs at the same time no longer disturb each other.
