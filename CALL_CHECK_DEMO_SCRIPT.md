# Call Check: 60-second demo script

Use your laptop’s built-in microphone and two scripted calls. If someone reads the caller’s lines, get their permission to be in the video. Start a fresh Call Check session before each call so the first call’s rolling context can’t affect the second.

| Time | What to show | What to say |
| --- | --- | --- |
| 0:00–0:08 | Open the terminal with Call Check ready. Put “Scripted calls” on screen. | **Presenter:** “Call Check is a laptop prototype that listens for warning signs while a call is happening. It doesn’t save the call.” |
| 0:08–0:16 | Turn Wi-Fi off and unplug Ethernet if connected. Run `python edge/call_check.py --mic` and show the mic name. | **Presenter:** “I’m using the built-in mic. The speech model is already on this computer.” |
| 0:16–0:29 | Read the suspicious line and pause. Show the actual terminal output. | **Caller:** “You must buy gift cards right now.” **Presenter:** “It flagged the payment request. I’d hang up and call a number I already trust.” |
| 0:29–0:42 | Stop with Ctrl+C, then run the same command again. Wait briefly after the ordinary line. | **Caller:** “Your jacket is at the front desk.” **Presenter:** “No alert on this line. That doesn’t prove a call is safe; it just didn’t match these rules.” |
| 0:42–1:00 | Highlight the warning categories, then show the repo or one-pager. | **Presenter:** “The terminal shows reasons, not a transcript. Next I’d test which phrases get missed once the speech is noisier or comes through a phone.” |

Rehearse both lines before recording. If the live mic misses a line, show the miss or use the browser demo and label it “scripted text replay, not live recognition.” Don’t read a sample warning as though it appeared live. Only say the demo ran offline if you actually disconnected the network for the take.
