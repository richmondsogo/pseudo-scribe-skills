# Canonical Academic Markdown IR and Style Reference

## Chapter Template (`ch01.md`)

```markdown
---
chapter: 1
title: "TCP Flow and Congestion Control"
course_code: "CSC305"
---

## Introduction

Two to three concise paragraphs explaining what this chapter covers, why it matters, and how it connects to the rest of the course.

## Core Concept

**Definition (Goodput).** Application-layer useful bits per second delivered, excluding protocol headers and retransmissions.

| Mechanism | Protected Resource | State Variable |
| :--- | :--- | :--- |
| Flow Control | Receiver buffer | `rwnd` |
| Congestion Control | Network routers | `cwnd` |

```ascii
Sender (cwnd) ---> [ Bottleneck Link ] ---> Receiver (rwnd)
```

> [!NOTE] Instructor Notation
> Keep `a = 0.125` in `RTT_est = (1 - a)*RTT_est + a*RTT_sample`.

$$
W_{\text{eff}} = \min(\text{cwnd}, \text{rwnd})
$$

## Conclusion

Brief synthesis connecting this chapter to the next topic.

## Tutorial Questions

1. Compare Flow Control and Congestion Control.
2. Compute `RTT_est` after `RTT_sample = 120 ms` starting from `100 ms` (`a = 0.125`).
3. Explain why Goodput is smaller than raw Throughput.
4. Contrast TCP Tahoe and TCP Reno after three duplicate ACKs.
5. Describe Zero Window Probing when `rwnd = 0`.
6. Trace `cwnd` across five round trips starting from `1 MSS`.
```

## Style Rules
- Target 300-level undergraduate clarity unless `meta.level` specifies otherwise.
- Explain every concept as if the reader has never seen it before; prefer explanation over memorization.
- Use plain, everyday academic English: rigorous without sounding overly formal or stiff.
- Keep paragraphs short to medium length, and use concrete examples or simple analogies when an idea is hard.
- Define every technical term before relying on it.
- Escape literal currency `$` as `\$`.
- Keep ASCII diagram lines `<= 78` characters so LaTeX `verbatim` and HTML never wrap.
- Never write em dashes (`\u2014`) or `--` prose dashes.

## Good vs. Bad Examples

| Aspect | Bad (Avoid) | Good (Use Instead) |
| :--- | :--- | :--- |
| **Chapter title** | `Discuss TCP congestion control` | `TCP Flow and Congestion Control` |
| **Prose voice** | `In this section, we shall now explore congestion [em dash] an intriguing bottleneck.` | `Congestion occurs when routers receive more packets than their outgoing links can forward.` |
| **Instructor math** | Rewriting `a = 0.125` to `\alpha = 0.125` or guessing `40*0.875 + 64*0.125 = 42` | Verifying `(1 - 0.125)*40 + 0.125*64 == 43.0` in Python and keeping `a = 0.125` verbatim |
| **ASCII diagram** | 95-character wide box that wraps and breaks `verbatim` in PDF | Compact `<= 78`-character diagram showing each step cleanly |
