# NetProbe

Measures where time goes when fetching a URL, and names the slowest part. This file is the shared vocabulary.

## Language

**Phase**:
One timed step of a request: dns, tcp, tls, ttfb, download.
_Avoid_: layer, stage, step

**Run**:
One cold request on a fresh connection that yields one timing per phase.
_Avoid_: sample, iteration, attempt

**Bottleneck**:
The phase with the largest median across runs.
_Avoid_: slowest layer, culprit

**System lookup**:
DNS resolved through the operating system's resolver (hosts file, cache, configured servers).
_Avoid_: default DNS, normal DNS

**Direct lookup**:
DNS resolved by sending one query straight to a chosen resolver, bypassing the operating system.
_Avoid_: custom DNS, raw DNS

**Injected delay**:
A known pause a test server adds on the wire (before handshake, before response, between body chunks, before a DNS answer).
_Avoid_: fake delay, mock delay

**Shaped delay**:
Real packet delay added to network traffic by the operating system's traffic shaper.
_Avoid_: simulated latency

**Simulated delay**:
A pause added by patching code inside the process, never on the wire. Does not count as proof that a phase is measured correctly.
_Avoid_: mocked latency

**Ground truth**:
The delay a test deliberately adds, used to check that the tool blames the right phase.
_Avoid_: expected value, baseline
