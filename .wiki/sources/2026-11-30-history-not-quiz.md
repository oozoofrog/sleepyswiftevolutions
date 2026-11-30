---
type: chronicle
date: "2026-11-30"
---

# History, not a quiz

The creator found the SE-0007 opening odd. It asked "Swift 3에서는 첫 줄을 어떻게 쓸까?" and then said "답은 for i in 0..<3입니다" (`"답을 준다는게 이상합니다. 이건 역사서입니다. 코드를 가르치는게 아닙니다. 그보다는 이것이 뭐가 문제였는지 보여주는예시가 더 좋을지도몰라요."`). The creator then extended the principle to the whole series.

Decision: episodes open on a documented example from the time that shows what the proposal treated as a problem, not on a quiz with an answer. SE-0007 now opens on the 2015 GitHub gist quoted in the proposal. It highlights the four places where the code handles the index `i` to read one array value. Next comes the proposal's list of disadvantages: equivalent to `for-in`, longer, poor fit with collections, encourages `++`, seen mostly in beginners' code. The gist loop ran under Swift 2.2 with both deprecation warnings and failed under Swift 3.0. [Verification](../../episodes/SE-0007/research.md)

Updated: [editorial direction](../../_context/editorial-direction.md), the script prompt in `src/services/script-generator.ts` and the `oozoofrog-mode` skill. SE-0001 to SE-0006 stay as published.
