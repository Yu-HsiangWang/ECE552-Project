# Final presentation: slide text and speaker notes

Generated from `Presentation/deck/` (the source of the Slides artifact). Each slide lists its visible text, then the speaker notes.

<!-- slide 1: cover -->
## 1. Hawkeye & Mockingjay in gem5
- CS 550 / ECE 552 FINAL PROJECT
- Two cache policies that learn from a perfect, future-knowing one, rebuilt and tested in a real simulator
- Vito Wang · Endong Dai · Xiaotian Tong
- CPU
- L1 and L2 caches
- Last-level cache
- our policies decide what stays
- Main memory
- hundreds of cycles away
- 1 Problem
- which line to throw out when the cache is full
- 2 Build
- two published policies, made to run in gem5
- 3 Check
- every decision compared with a reference model
- 4 Results
- where they win, and why they sometimes lose

**Notes:** We are Vito, Endong and Xiaotian. Our project is about one small decision that every processor makes billions of times: when the last-level cache is full, which piece of data should it throw out? A bad choice sends the processor to main memory, which takes hundreds of cycles. We took two published policies, Hawkeye and Mockingjay, that learn this decision from a perfect policy that knows the future. Neither existed in gem5, so we built them there, checked every single decision they make, and measured where they help and where they hurt. The talk follows the four steps at the bottom: the problem, what we built, how we checked it, and the results.

<!-- slide 2: problem -->
## 2. When the cache is full, what should leave?
- A wrong choice means a trip to main memory: hundreds of cycles
- E
- new data arrives
- A
- B
- C
- D
- The cache is full. One of A–D must go.
- LRU, the usual rule: throw out the one used longest ago.
- LRU fails on loops
- Loop over 5 items with only 4 slots: A B C D E A B C … LRU always throws out the item needed next.
- Every access misses
- LRU fails on one-time data
- A stream that is never reused pushes the useful data out.
- Useful data is lost

**Notes:** Here is the problem in one picture. The cache holds A, B, C and D, and new data E arrives. One of them has to leave. The usual rule is LRU: throw out whatever was used longest ago. It sounds reasonable, but it fails in two common situations. First, a loop that is just a bit bigger than the cache. With five items and four slots, LRU always throws out exactly the item we need next, so every single access misses. Second, data that is used only once, like a big stream, pushes the useful data out of the cache. Each of these misses costs a trip to main memory, which is hundreds of cycles.

<!-- slide 3: idea -->
## 3. The ideal policy needs to see the future
- Two published policies learn from what the ideal would have done
- Belady’s OPT (1966)
- Throws out the data needed furthest in the future.
- Perfect, but no hardware can see the future
- Hawkeye (2016)
- Replays OPT on past accesses and learns, for each instruction, whether its data is worth keeping.
- A keep-or-toss label
- Mockingjay (2022)
- Learns when each piece of data will be used again, and throws out the one needed last.
- An expiry date on every line

**Notes:** The perfect answer has been known since 1966. Belady’s algorithm, called OPT, throws out the data that will be needed furthest in the future. It is provably the best, but no real hardware can see the future. Hawkeye and Mockingjay get around this by learning from the past. Hawkeye looks back at recent accesses, works out what OPT would have done, and learns for each instruction whether the data it brings in is worth keeping. It is like putting a keep-or-toss label on the data. Mockingjay goes one step further. It learns when each piece of data will be used again, like an expiry date, and throws out the one that will be needed last, which is exactly what OPT does.

<!-- slide 4: built -->
## 4. What existed, and what we built
- The algorithms are published. Making them work in gem5 was our job.
- Already existed (not our work)
- The two papers, i.e., the algorithms
- The authors’ code for ChampSim, a different simulator. It does not run in gem5.
- gem5 with its built-in LRU, RRIP, DRRIP and SHiP. We only use them as baselines.
- The SPEC CPU2017 programs
- What we built
- Hawkeye and Mockingjay for gem5, from the papers (~650 lines of C++ each)
- Workarounds for what gem5 can’t do, e.g., skip storing new data
- Fixes for 3 gem5 bugs that broke learning or kept programs from starting
- Test programs, 2 Python reference models, a decision checker
- 108 SPEC simulations and a trace-based analysis

**Notes:** To be clear about what is ours. The algorithms come from the two papers. The authors also published code, but it is written for ChampSim, a different and much simpler simulator, and it cannot run in gem5. gem5 itself already has LRU, RRIP, DRRIP and SHiP, and we only use those as baselines. What we built is on the right. We wrote both policies for gem5 from the papers, about 650 lines of C++ each. gem5 cannot do some things the papers assume, for example it cannot skip storing a new line, so we designed workarounds. We found and fixed three gem5 bugs, two that broke the learning and one that kept programs from starting. We also wrote test programs, two Python reference models and a checker, and ran 108 SPEC simulations.

<!-- slide 5: check -->
## 5. Every decision checked, one by one
- gem5’s log is replayed through our own Python models: 0 mismatches
- Run a program in gem5
- test patterns, gcc, omnetpp
- Log every cache event
- accesses, writebacks, evictions
- Python model decides again
- its own predictions and victims
- Compare every step
- same prediction? same victim?
- 3.0 M
- cache accesses replayed, both policies together
- 0
- mismatches in any prediction, priority or eviction
- 2 / 2
- bugs we planted on purpose were caught

**Notes:** How do we know our versions are correct, and not just running? We made gem5 write down every cache event and every decision. Then our own Python models, written separately from the C++ code, read the same events and make every decision again on their own: which data to keep, which to throw out, and every prediction. We compared the two step by step on our test patterns and on two real programs, gcc and omnetpp. That is three million cache accesses across both policies, and there was not a single mismatch. To make sure the checker is not too weak, we planted two small bugs on purpose, and it caught both of them immediately.

<!-- slide 6: patterns -->
## 6. Test patterns: both learn what LRU cannot
- Miss rate after 20 passes over the data (lower is better)
- Loop bigger than the cache
- 3 MB array, 2 MB cache
- LRU
- 100%
- BRRIP
- 40.6%
- Hawkeye
- 41.0%
- Mockingjay
- 44.5%
- OPT (ideal)
- 36.5%
- Reused data + one-time stream
- 1 MB reused, 24 MB streamed
- LRU
- 100%
- BRRIP
- 95.4%
- Hawkeye
- 88.7%
- Mockingjay
- 91.2%
- OPT (ideal)
- 88.4%
- Hawkeye is within 0.3 points of the ideal on the mix. Mockingjay learns more slowly: from 6 to 20 passes, its gap to Hawkeye shrinks from 10 to 3 points on the loop.

**Notes:** First, two small test programs that we wrote to show the patterns from the problem slide. On the left, a loop that is a bit bigger than the cache. LRU misses every single time, as expected. Hawkeye and Mockingjay keep part of the loop and cut the misses by more than half, close to the ideal OPT. BRRIP, a built-in policy designed for exactly this pattern, does about as well. On the right, reused data mixed with a stream that is used only once. Here the built-in policies barely help, while Hawkeye is within 0.3 points of the ideal. Mockingjay gets there more slowly. It needs more passes to learn, and its gap to Hawkeye shrinks as the program runs longer.

<!-- slide 7: mcf -->
## 7. Memory-heavy program: Mockingjay wins most
- IPC speedup over LRU on mcf, the one memory-heavy SPEC program
- Best built-in policy
- Hawkeye
- Mockingjay
- +1.2%
- +1.6%
- +1.0%
- 0.0%
- +1.4%
- +4.0%
- +1.5%
- +7.6%
- +14.4%
- 1 MB cache
- 2 MB cache
- 4 MB cache
- +14%
- faster on a 4 MB cache, with 19% fewer misses
- ~2×
- Mockingjay’s gain over Hawkeye’s at 2 and 4 MB, the same order as in the papers

**Notes:** Now real programs from SPEC CPU2017. We tested six, and mcf is the one that really stresses memory: it misses in the cache about forty times more often than the others. This is the kind of program the original papers focus on, and here both learning policies clearly win. The gray bars are the best of gem5’s built-in policies, which gain at most one and a half percent. Hawkeye gains up to 7.6 percent, and Mockingjay up to 14.4 percent with a 4 megabyte cache, where it removes 19 percent of the misses. At 2 and 4 megabytes Mockingjay gains about twice as much as Hawkeye, which is the same order the papers report.

<!-- slide 8: room -->
## 8. Most programs leave little room to win
- Misses the ideal policy (OPT) could remove, relative to LRU
- Same 2 MB cache traces, replayed from an empty cache
- xalancbmk
- 55%
- mcf
- 27%
- xz
- 4.8%
- gcc
- 2.8%
- omnetpp
- 0.9%
- deepsjeng
- 0.2%
- omnetpp: every policy loses to LRU
- Its misses are almost all data it has never touched before. Nothing is left to win, so every wrong guess is a pure loss.
- Hawkeye: 20% more misses than LRU

**Notes:** On the other programs the gains were small, and some were losses. To understand why, we recorded every cache access and asked how many misses the ideal policy could remove compared with LRU. On xalancbmk and mcf there is a lot of room, 55 and 27 percent. On the other four programs there is almost none, below 5 percent. omnetpp is the extreme case. Its misses are almost all data it has never touched before, so the ideal policy removes less than one percent. When there is nothing to win, any wrong guess is a pure loss, and that is why every policy, even gem5’s built-in ones, loses to LRU on omnetpp. Hawkeye loses the most there, with 20 percent more misses.

<!-- slide 9: lessons -->
## 9. Why the learning policies sometimes lose
- Three blind spots we found by tracing every cache access
- Every instruction looks new
- In gem5, each instruction line has its own ID, so many are never learned, and some are wrongly thrown out.
- Fix: always keep them. gcc goes from 6% more misses to 3% fewer.
- Learning from only 3% of the cache
- Hawkeye learns from 64 of 2,048 sets. Hot code that never touches them is never corrected.
- One function reuses its data ~130 times, yet Hawkeye marks it “toss” every time.
- Mockingjay can’t see far
- It tracks reuse only up to 128 accesses per set. In a big 4 MB cache, longer reuses look dead.
- xalancbmk, 4 MB: 30% more misses than LRU, but only 0.5% slower.

**Notes:** Our traces also show three blind spots in the policies themselves. First, in gem5 every instruction line carries its own ID, so the predictor sees each one as brand new. Many are never learned, and some get thrown out by mistake. A one-line fix, always keeping instruction lines, turns gcc from a small loss into a small win. Second, Hawkeye only learns from 64 of the 2,048 sets in the cache, about 3 percent. Some hot code never touches those sets, so its prediction is never corrected. One function in omnetpp reuses its data about 130 times, yet Hawkeye marks it to be thrown out every single time. Third, Mockingjay only tracks reuse up to 128 accesses per set. In a big cache, data that comes back later looks dead to it, so on xalancbmk with 4 megabytes it has 30 percent more misses than LRU, although the program is only half a percent slower.

<!-- slide 10: summary -->
## 10. Takeaways
- Both policies work in gem5, and we know where they help
- Built and verified
- Hawkeye and Mockingjay run in gem5, written from the papers, with every decision checked against our models.
- They win where memory matters
- On mcf, up to 14% faster than LRU, and Mockingjay beats Hawkeye, as the papers report.
- They can lose where LRU is already near-ideal
- Instruction lines, sampling blind spots and a short horizon explain the losses.
- Thank you. Questions?

**Notes:** To wrap up. First, we built both policies in gem5 from the papers and checked every decision they make against our own models. One design choice we had to make, storing data that Mockingjay would normally skip, costs it at most 4.7 percent more misses. Second, where memory really matters, as in mcf, both policies beat everything built into gem5, and Mockingjay beats Hawkeye, which matches what the papers report. Third, where LRU is already close to ideal, learning can only hurt, and our traces show why: instruction lines, the sets that are never sampled, and Mockingjay’s short horizon. Natural next steps are testing with hardware prefetchers and multiple cores. Thank you, and we are happy to take questions.
