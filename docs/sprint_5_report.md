Adam Raifsnider
CS457: Computer Networks and The Internet
Professor Haefner
Colorado State University
12/6/2026
***
# Sprint 5
### Impairment & Reconnection Test Report
##### CML Link Condition Parameters
![](../images/linkconditions.png)
##### TCP Retransmissions (`tcp.analysis.retransmission`).
![](../images/retransmitted.png)
##### TCP Duplicate ACKs (`tcp.analysis.duplicate_ack`) and out-of-order delivery.
![](../images/duplicateack.png)
![](../images/outoforder.png)
##### Timeouts and RTT delays during message exchanges.
![](../images/rtt.png)

##### Stateful Reconnection Console Logs
**Client and server terminal console outputs capturing an abrupt disconnection (`ConnectionResetError` / `BrokenPipeError`).**
*Server:*
```
Client 1 disconnected: [WinError 10054] An existing connection was forcibly closed by the remote host
```
*Client:*
```
Socket error: [WinError 10054] An existing connection was forcibly closed by the remote host
```

**Server console logs confirming game state preservation in memory during the grace period.**
```
Client 1 disconnected: [WinError 10054] An existing connection was forcibly closed by the remote host
{'msg_type': 'CONNECTED', 'player_id': 1, 'game_started': True}
Client has connected as player 1
{'msg_type': 'STATE_UPDATE', 'active_color': 'RED', 'active_type': 'WILD_DRAW_FOUR', 'active_player_id': 1, 'turn_order': [2, 1], 'player_hand_sizes': [{'id': 1, 'hand_size': 6}, {'id': 2, 'hand_size': 11}], 'my_hand': [{'color': <Color.RED: 'RED'>, 'type': <CardType.SIX: '6'>}, {'color': <Color.RED: 'RED'>, 'type': <CardType.REVERSE: 'REVERSE'>}, {'color': <Color.RED: 'RED'>, 'type': <CardType.ZERO: '0'>}, {'color': <Color.WILD: 'WILD'>, 'type': <CardType.WILD: 'WILD'>}, {'color': <Color.YELLOW: 'YELLOW'>, 'type': <CardType.SEVEN: '7'>}, {'color': <Color.WILD: 'WILD'>, 'type': <CardType.WILD: 'WILD'>}, {'color': <Color.RED: 'RED'>, 'type': <CardType.TWO: '2'>}, {'color': <Color.WILD: 'WILD'>, 'type': <CardType.WILD: 'WILD'>}, {'color': <Color.WILD: 'WILD'>, 'type': <CardType.WILD_DRAW_FOUR: 'WILD_DRAW_FOUR'>}, {'color': <Color.WILD: 'WILD'>, 'type': <CardType.WILD_DRAW_FOUR: 'WILD_DRAW_FOUR'>}, {'color': <Color.WILD: 'WILD'>, 'type': <CardType.WILD: 'WILD'>}]}
```

**Client reconnection output showing successful state resumption (`STATE_RESUME`) without loss of player score, turn order, or board progress.**
```
python -m src.client.client -i localhost
Successfully resolved hostname: localhost
Successfully connected to server!
Server connection confirmed! You are player 1
REJOINED GAME!
It's your turn!
Card in play: RED WILD_DRAW_FOUR
Upcoming turn order: Player 2 -> Player 1
Player hand sizes: Player 1, 6 cards. Player 2, 11 cards
Your hand:
  1. RED 2
  2. RED 2
  3. BLUE 4
  4. BLUE DRAW_TWO
  5. WILD WILD
  6. YELLOW 6
------------------
Notifications: Type 'help' below for info on the possible inputs!
------------------
>
```
### Architectural Choices & Project Retrospective Report
##### Architectural Model Selection (Threads vs. Selectors)**:
As this is my first program which communicates over the network, I mostly chose threads in order to reduce cognitive overhead and simplify the debugging process. Although threading generally introduces resource overhead and is less scalable then selectors, the small scope of this project made these tradeoffs less important than maintainability. Through threading I simply used the producer and consumer design pattern to make a highly traceable flow of protocol messages which greatly simplified the learning process.

Though I stand by my decision to prioritize maintainability for my first iteration I've created here, if I were to restart this project I'd likely choose selectors instead for their performance benefits over threads. Threads require more memory for their stacks, cause extra processing overhead for the OS to switch between threads, and necessitate the use of synchronization structures like mutexes and thread-safe queues to prevent race conditions or data access collisions. Though I was more familiar with threads, I now see that if I had more experience with selectors, I could accept the possible complexities of event-driven concurrency and reduce performance overhead while still maintaining traceability.

##### Library Choices & Rationale
- `socket`: This library facilitates the TCP socket connections for client/server communications.
- `sys`: This library is only used to allow the client and server to exit.
- `argparse`: This library streamlines the creation and processing of command line arguments by abstracting away much of the manual work involved in setting up accepted inputs and parsing them when received.
- `threading`: This library is used to create dedicated threads which manage inputs and outputs from connection handlers and client sockets. In particular, a producer and consumer design pattern is used to sequence the inputs and outputs from these threads.
- `queue`: This library facilitates the producer and consumer design pattern alongside threads. Each thread gets an input and output queue which it uses to sequence the messages it receives and prevent out-of-sequence actions and race conditions
- `time`: The only method from this library that is used is sleep, which is used once in client before exiting in order to allow all cleanup to finish before concluding.
- `dataclasses`: This library is used for a few of the model classes in the architecture in order to enforce them as data classes instead of regular object classes. This helped preserve clean code.
- `json`: This library facilitated the newline terminated json format of protocol messages throughout the architecture.
- `enum`: This library is used to preserve clean code by limiting the types of inputs and outputs certain classes were allowed to accept.
- `random`: This library is used to pseudo-randomly generate cards when drawn.
- `prompt_toolkit`: This library allowed me to render an actual user interface for the user all at once instead of simply printing the user interface line-by-line. It also makes the division of responsibility clearer, as the ui is rendered in one method only, preventing situations where an error might be printed on top of user input, interrupting them.
##### Project Retrospective
**What Went Right**: Highlights of successful design decisions, protocol schema clarity, network deployment, and resilience mechanisms.

The most successful design decisions I made were the separation between game logic, connection logic, client communication, and user interface, as well as prioritizing traceability of protocol messages. Overall, my architecture treats the main server thread as the authoritative source of truth over the entire system, which allows a clear hierarchy of authority where lower levels of authority make requests to higher levels of authority, and simply relay the higher authority system's response back to the lower levels. I also ensured that there are plenty of human-readable print statements that allow messages to be traced from one part of the system to the next without much guessing. Together, this created an architecture that I'm actually quite proud of, as despite it's general messiness, it is very easy to debug with the clarity of it's outputted messages.

**What Could Be Improved**: Honest self-reflection on implementation roadblocks encountered, alternative designs considered, potential performance optimizations, and features for future refinement.

A few things that could have been improved are that I did not make good use of testing tools, the protocol became a bit muddy when passing messages between threads rather than over the network, and I did not do enough planning before starting. I mainly used tests for a few methods related to server-side game logic towards the beginning, but once the network logic was complete, I started doing manual tests instead, which took much longer than doing integration tests might have taken. While implementing reconnection functionality, I decided to make a dedicated listener thread for new client sockets which passed protocol messages between server threads to approve or deny connections. Through this, I started getting muddier about defining protocols, leaving them out of the protocol file, and having blurry rules on what format the protocol messages should take when transferred between threads. Ultimately though, my biggest mistake was making a plan without fully understanding the implementation implications. I ended up completely abandoning most of my plan and creating protocols and architecture on the spot because my plans were simply unrealistic, and without a unifying plan, the architecture is not very clean at all.