---
title: "ta-link: A Low-Latency Connectionless Transport over IEEE 802.11 Vendor-Specific Action Frames"
abbrev: "ta-link"
category: exp
docname: draft-kodama-talink-00
submissiontype: IETF
ipr: trust200902
v: 3
date: 2026-12-21
venue:
  github: "tadfmac/ta-link-spec-draft"
  latest: "https://tadfmac.github.io/ta-link-spec-draft/"
keyword:
  - 802.11
  - action frame
  - low latency
  - MIDI
  - connectionless transport
author:
  -
    fullname: "Hideyuki Kodama"
    organization: "TripArts Music"
    email: "tadfmac@gmail.com"

normative:
  IEEE802.11:
    title: "IEEE Standard for Information Technology--Telecommunications and Information Exchange between Systems Local and Metropolitan Area Networks--Specific Requirements - Part 11: Wireless LAN Medium Access Control (MAC) and Physical Layer (PHY) Specifications"
    author:
      org: IEEE
    date: 2021
    seriesinfo:
      IEEE Std: 802.11-2020
  IEEE802c:
    title: "IEEE Standard for Local and Metropolitan Area Networks: Overview and Architecture--Amendment 2: Local Medium Access Control (MAC) Address Usage"
    author:
      org: IEEE
    date: 2017
    seriesinfo:
      IEEE Std: 802c-2017

informative:
  RFC768:
  RFC791:
  RFC1982:
  RFC3758:
  RFC6295:
  RFC6298:
  RFC7942:
  RFC8085:
  RFC8691:
  RFC9293:
  NMIDI2:
    title: "Network MIDI 2.0 (UDP) Transport Specification, Version 1.0"
    author:
      org: The MIDI Association and AMEI
    date: 2024-11
    seriesinfo:
      "Document": "M2-124-UM"
  IEEE802.15.4:
    title: "IEEE Standard for Low-Rate Wireless Networks"
    author:
      org: IEEE
    date: 2020
    seriesinfo:
      IEEE Std: 802.15.4-2020
  BT-CORE:
    title: "Bluetooth Core Specification, Version 6.2"
    author:
      org: Bluetooth SIG
    date: 2025
  BT-FEES:
    title: "Dues and Fees"
    author:
      org: Bluetooth SIG
    date: 2026
    target: https://www.bluetooth.com/fee-schedule/
  DECT-NR:
    title: "DECT-2020 New Radio (NR)"
    author:
      org: ETSI
    seriesinfo:
      ETSI TS: 103 636
  WFB-NG:
    title: "wfb-ng Data Transport Standard (Draft)"
    date: 2026
    target: https://github.com/svpcom/wfb-ng/blob/master/doc/wfb-ng-std-draft.md
  BLE-MIDI:
    title: "Specification for MIDI over Bluetooth Low Energy (BLE-MIDI), Version 1.0"
    author:
      org: MIDI Manufacturers Association
    date: 2015
  KARN:
    title: "Improving Round-Trip Time Estimates in Reliable Transport Protocols"
    author:
      - name: P. Karn
      - name: C. Partridge
    date: 1987
    seriesinfo:
      "ACM SIGCOMM": "Computer Communication Review, vol. 17, no. 5"
  ESPNOW:
    title: "ESP-NOW"
    author:
      org: Espressif Systems
    target: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/network/esp_now.html
  MIMUZ-LINK:
    title: "mimuz-link"
    target: https://github.com/mimuz/mimuz-link

--- abstract

This document specifies ta-link, a thin connectionless transport that
carries small datagrams between nearby devices with low latency,
using IEEE 802.11 Action frames of the Vendor Specific category,
without association to an access point.  It defines the frame format,
addressing, transport-level acknowledgement and retransmission with a
per-send retry limit and lifetime, duplicate detection across sender
restarts, channel move and receiver busy announcements, and an
abstract service interface.  The protocol does not depend on any
particular chip, driver, or operating system; what it needs from the
802.11 implementation is stated as a set of requirements.

--- middle

# Introduction

Some microcontroller Wi-Fi stacks include a proprietary connectionless
transport over 802.11, for example {{ESPNOW}}.  Such transports are
used for wireless musical instruments and controllers; with them, an
application-level round trip between two devices takes about 1.6 ms
({{impl-status}}).  Their frame format and behaviour are defined and
changed by one vendor, which publishes neither an interoperability
specification nor terms under which others may implement them.

ta-link aims to provide the same class of service with an open
specification, so that independent implementations on different chips
and operating systems can interoperate.  Its first user is a MIDI link
protocol {{MIMUZ-LINK}}.

Anyone may implement this specification without fee or membership.
The author does not assert any patent rights against implementations
of this specification, and the editor's copy of this document is also
available under the Creative Commons Attribution 4.0 International
license (CC BY 4.0).

The design follows one rule: the transport provides mechanisms, and
the upper layer decides policy (which peers to talk to, which channel
to use, which data needs acknowledgement, how many peers).  Defaults
favour latency over throughput.

## Motivation: Why Not IP and UDP {#why-not-ip}

The main reason is that, as far as the author is aware, there is no
open specification for this use case: connectionless exchange of small
messages between nearby devices, without infrastructure, with
round-trip times well below a few milliseconds, on widely available
low-cost hardware, which anyone can implement and ship without
membership in a closed organisation or per-product fees.  Each
existing option misses at least one of these conditions:

* Open, but over IP: RTP-MIDI {{RFC6295}} and Network MIDI 2.0 (UDP)
  {{NMIDI2}}.  Both need an IP network (see below).  Network MIDI 2.0
  adds retransmission requests and forward error correction above UDP.
* Open, but slower: the IEEE 802.15.4 MAC {{IEEE802.15.4}} is
  connectionless and openly available, but at 250 kbit/s its airtime
  and channel access alone are estimated to make a round trip take a
  few milliseconds.
* Fast enough, but closed or restricted: Bluetooth Low Energy (used by
  BLE-MIDI {{BLE-MIDI}}) supports connection intervals down to 375
  microseconds since {{BT-CORE}}, but a product must be qualified by
  the Bluetooth SIG, which requires membership (not available to
  individuals or sole proprietors) and a per-product fee {{BT-FEES}}.
  Wi-Fi Aware and Wi-Fi Direct are Wi-Fi Alliance specifications used
  under its terms, and Wi-Fi Direct requires group formation.  Thread
  and Zigbee are licensed to their members.  DECT NR+ {{DECT-NR}} is
  an ETSI standard under fair, reasonable, and non-discriminatory
  (not necessarily royalty-free) terms, in the 1.9 GHz band, with few
  available chips.
* Fast enough, but proprietary: {{ESPNOW}} and similar vendor
  transports.  Implementations by others exist, but they reproduce an
  undocumented format without the vendor's terms and can stop working
  when the vendor changes it.

The closest openly published specification found over raw 802.11 is
{{WFB-NG}}, which carries broadcast data with forward error
correction for long-range video; it has no acknowledgement or
retransmission and does not address this use case.

Using IP {{RFC791}} and UDP {{RFC768}} over 802.11 instead does not
meet the latency goal, for the following reasons:

1. Network attachment: IP over 802.11 normally requires association
   to an access point.  In infrastructure mode, frames between two
   stations of the same network are relayed by the access point, so
   each datagram occupies the medium twice and waits in the access
   point's queue.  Ad hoc (IBSS) mode and communication outside the
   context of a BSS (OCB, used by IPv6 over 802.11-OCB {{RFC8691}})
   avoid the access point, but are not available on many embedded
   Wi-Fi implementations.  Association, address configuration, and
   address resolution also delay the first message after power-on.
2. Transport semantics: UDP has no acknowledgement or retransmission.
   TCP {{RFC9293}} retransmits, but delivers in order, so one lost
   segment delays all later data, and it has no per-message lifetime.
   SCTP with partial reliability {{RFC3758}} and unordered delivery
   provides per-message lifetime without ordering, but it runs over IP
   and needs association setup, so reason 1 applies.  Real-time
   control data needs retransmission bounded per message ("do not
   resend a Note On that is already too late") without ordering.
3. Overhead (a secondary factor): LLC/SNAP, IPv4, and UDP headers add
   36 octets to every frame, about 48 microseconds at 6 Mbit/s.  The
   ta-link fields that replace them are 13 octets (Category, OI,
   header, and Epoch), a saving of about 31 microseconds per frame,
   which is small compared with the preamble and channel access.

ta-link therefore sits directly on the 802.11 MAC and provides only
what this use case needs.  Where devices are already on an IP
network and the latency of that network is acceptable, IP-based
protocols such as RTP-MIDI or Network MIDI 2.0 remain the better
choice.

## Requirements Language

{::boilerplate bcp14-tagged}

## Terminology

ta-link entity (TLE):
: An implementation of this specification on one device.

Upper layer:
: The user of the ta-link service.

Lower layer:
: The IEEE 802.11 MAC and PHY {{IEEE802.11}} that transmit and
  receive the frames.

Peer:
: Another TLE, identified by its MAC address.

Individually addressed frame:
: A frame whose Address 1 is the MAC address of one peer.

Group addressed frame:
: A frame whose Address 1 is the broadcast address
  FF:FF:FF:FF:FF:FF.

Link-layer acknowledgement (L-ACK):
: The 802.11 Ack frame returned by the receiving station's MAC for an
  individually addressed frame.

Transport acknowledgement (T-ACK):
: A ta-link ACK frame ({{ack-body}}) or a piggybacked acknowledgement
  ({{piggyback}}).

Attempt:
: One transmission of a DATA frame by the TLE.  Retransmissions done
  by the lower layer within one attempt are not counted.

Acknowledged send:
: A send of an individually addressed DATA frame with the AR flag set.

Outstanding send:
: An acknowledged send whose result has not yet been decided.

Sender epoch:
: A one-octet value chosen at random by a TLE each time it starts.

Network ID:
: A 16-bit value that separates independent ta-link networks on the
  same channel.

Lifetime:
: The time after which an acknowledged send is not attempted again.

## Versions {#versions}

Three numbers are used, and they are independent of each other:

Specification version:
: The version of this specification as a document.  This document is
  specification version 0.1.4.  Earlier private drafts called "v0.1"
  to "v0.3" are 0.1.1 to 0.1.3.

Wire version:
: The value carried in the Version field of every frame ({{header}}).
  **This specification defines wire version 4 (0x04).**  Each
  specification version states its wire version explicitly; the wire
  version is not derived from the specification version.

Internet-Draft revision:
: The revision number of this Internet-Draft (-00, -01, ...).

A new wire version is assigned only when a change makes frames or
procedures incompatible with the previous wire version.  Changes that
do not affect interoperation (editorial changes, clarifications, and
compatible extensions that use reserved flags or CTRL subtypes, which
receivers already ignore) keep the wire version.  Several
specification versions can therefore share one wire version.

Wire version values are never reused.  Values 0x01 to 0x03 were used
by earlier private drafts (0.1.1 to 0.1.3) and MUST NOT be assigned
again.  Value 0x00 is reserved.  Value 0xFF is reserved so that a
later specification can use it to indicate an extended version field;
a receiver that implements this specification discards it like any
other value.

Because this protocol is experimental, a receiver accepts only its
own wire version ({{rx}}), and a peer with another wire version
appears unresponsive.  To make this case visible, receivers count
such frames separately ({{mib}}).  Rules for accepting several wire
versions may be defined in a later specification.

# Architecture and Scope

~~~ ascii-art
+-------------------------------+
| upper layer (policy)          |  e.g., MIDI link protocol
+-------------------------------+
| ta-link entity                |  frames, ACK/retry, duplicates,
| (this document)               |  channel, events
+-------------------------------+
| lower layer: IEEE 802.11      |  requirements in Section 3
+-------------------------------+
~~~
{: title="Layering"}

How a TLE is attached to a particular radio driver (its hardware
abstraction layer) is an implementation matter and is out of scope.

The TLE provides:

* individually addressed and group addressed datagram transmission;
* for individually addressed data, optional acknowledgement with a
  per-send retry limit and lifetime, and exactly one result per send;
* duplicate discarding, including after a sender restart;
* channel setting and announced channel moves;
* an optional sender timestamp;
* receiver busy announcements;
* per-peer statistics and an event log.

The upper layer decides: which peers to communicate with; which
channel to use and when to move; which data requests acknowledgement;
retry limits and lifetimes; the maximum number of peers; and what to
do when a peer stops responding or the lower layer refuses
transmission.

ta-link does not guarantee in-order delivery.  A retransmitted DATA
frame can arrive after a later one.  An upper layer that needs order
uses the sequence number in the receive indication.

Out of scope: peer discovery and pairing, and channel selection
policy.  ta-link deliberately defines no security mechanism; see
{{security}}.

# Requirements on the Underlying 802.11 Implementation {#lower}

A TLE needs the following from the lower layer.  How they are obtained
is implementation-specific.

1. Transmit: send an 802.11 Action frame with the Address 1, Address 2,
   and Address 3 values given in {{machdr}}, on the current channel, at
   a PHY rate chosen by the implementation.
2. Link-layer acknowledgement: for individually addressed frames, run
   the 802.11 acknowledgement procedure (the receiver returns an Ack;
   the transmitter MAY retransmit at the link layer).
3. Receive: deliver received Vendor Specific Action frames whose
   Address 1 is the station's own address or the broadcast address,
   with the received signal strength (RSSI, dBm) and the receive time.
4. Channel: set and report the operating channel.
5. Clock: provide a time in microseconds ({{clock}}).
6. Transmit status (OPTIONAL): report, for each individually addressed
   frame, whether an L-ACK was received.  This is needed for the
   link-assisted acknowledgement mode ({{modes}}).
7. Operation without association: send and receive without being
   associated to an access point.

A report of L-ACK success does not prove that the receiving TLE got
the frame ({{la-result}}).

Implementations that need non-public functions of a particular driver
to meet these requirements confine that dependency to their own
hardware abstraction layer.  Such a dependency does not change the
frame format or the procedures in this document.

# Frame Format

## Conventions

Multi-octet fields of the ta-link header and bodies are little-endian
(least significant octet first), unlike most IETF protocols; this
matches the byte order of the 802.11 MAC header.  Fields of the 802.11
MAC header follow {{IEEE802.11}}.  Flags are given as bit masks.

## Overview

~~~ ascii-art
+------------+----------+----+---------+----------+------+-----+
| MAC header | Category | OI | ta-link | optional | body | FCS |
|     24     |    1     | 3  | hdr 8   |  0..7    |      |  4  |
+------------+----------+----+---------+----------+------+-----+
~~~
{: title="Frame Layout (lengths in octets)"}

The ta-link header immediately follows the OI.  There is no
destination field in the body; the destination is Address 1.

## MAC Header {#machdr}

| Field | Value |
|---|---|
| Frame Control | Management, Action (0xD0 0x00) |
| Duration | Set by the lower layer |
| Address 1 | Individually addressed: destination peer. Group addressed: FF:FF:FF:FF:FF:FF |
| Address 2 | MAC address of the sending TLE |
| Address 3 | Individually addressed: MAC address of the sending TLE. Group addressed: FF:FF:FF:FF:FF:FF |
| Sequence Control | Assigned as specified in {{IEEE802.11}}; not used by ta-link |
{: title="MAC Header Fields"}

All individually addressed frames (DATA, ACK, and CTRL) MUST be sent
with Address 1 set to the destination.  A receiver MUST take the
destination from Address 1 and MUST NOT use Address 3 for any
decision.

## Category and Organization Identifier {#oi}

Category is 127 (Vendor Specific).  The Organization Identifier (OI)
is 32:22:E5 (provisional).  It is a value from the Administratively
Assigned Identifier (AAI) quadrant of the local address space of
{{IEEE802c}} (the low four bits of the first octet are 0x2); the other
bits were chosen at random.  It is not registered, so uniqueness is
not guaranteed, and receivers also check the Magic and Version fields.
If a Company ID is obtained from the IEEE Registration Authority, it
will replace this value.  Until then, this value is for experiments
only and MUST NOT be used in products.

A later wire version may change the Category (for example to the
Vendor Specific Public Action frame) if experience with other 802.11
implementations shows that Category 127 frames between unassociated
stations are not reliably delivered (see Open Issues).

## ta-link Header {#header}

~~~ ascii-art
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|     Magic     |    Version    |     Type      |     Flags     |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|      Network ID (LE)          |        Sequence (LE)          |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
~~~
{: title="ta-link Header"}

Magic:
: 0x7A (provisional).

Version:
: The wire version ({{versions}}).  This specification: 0x04.  A
  receiver MUST discard frames whose Version differs from its own.

Type:
: 1 = DATA, 2 = ACK, 3 = CTRL.  Other values are reserved; receivers
  discard frames with them.

Flags:
: See {{flags}}.

Network ID:
: Chosen by the upper layer.  0xFFFF means "any network" and is used
  only for discovery: only DATA frames without acknowledgement MAY
  carry it, and every receiver accepts such frames regardless of its
  own Network ID.  ACK and CTRL frames never cross networks
  ({{rx}}).

Sequence:
: Per-sender sequence number.  The sender increments it by one for
  each new DATA or CTRL frame, modulo 2^16, and uses the same value
  for retransmissions and for repetitions of the same CTRL
  announcement.  The initial value MUST be chosen at random at each
  start.  ACK frames carry 0.

## Flags {#flags}

| Mask | Name | Meaning |
|---|---|---|
| 0x01 | AR | Acknowledgement requested. DATA only, individually addressed only |
| 0x02 | TS | Timestamp field present |
| 0x04 | PA | Piggybacked ACK field present |
| 0x08 | RT | DATA: this attempt is a retransmission. ACK: an acknowledged DATA carried RT |
| 0x10 | SEC | Reserved. MUST be 0; frames with SEC set MUST be discarded ({{security}}) |
| 0x20 | EP | Epoch field present |
| 0x40 | HA | DATA with AR only: link-assisted mode ({{modes}}) |
| 0x80 | - | Reserved. MUST be 0 on send; ignored on receipt |
{: title="Flags"}

## Optional Fields

When their flags are set, optional fields follow the header in this
order:

| Field | Flag | Octets | Content |
|---|---|---|---|
| Timestamp | TS | 4 | Sender clock when the send was requested, microseconds, modulo 2^32 |
| Piggybacked ACK | PA | 2 | Sequence number of one DATA frame from the destination being acknowledged |
| Epoch | EP | 1 | Sender epoch ({{dup}}) |
{: title="Optional Fields"}

DATA and CTRL frames MUST carry the Epoch field.  ACK frames MUST NOT
carry any optional field.  Receivers discard frames that violate
either rule ({{rx}}).

## Bodies

### DATA

Upper-layer data follows the optional fields.  Its length is given by
the frame length.

### ACK {#ack-body}

A Count octet n (1 or more) followed by n sequence numbers of 2 octets
each.  An ACK frame is individually addressed to the sender of the
acknowledged DATA frames.  Receivers MUST accept n up to at least 8.

### CTRL

After the Epoch field: a Subtype octet and its body.

| Subtype | Name | Body |
|---|---|---|
| 0x01 | Channel move | New channel (1 octet), delay until the move in ms (2) |
| 0x02 | Busy | Time in ms during which the sender cannot return acknowledgements (2); 0 means available again |
{: title="CTRL Subtypes"}

Other subtypes are reserved and ignored on receipt.

## Length

The maximum upper-layer data length is 1400 octets.  An implementation
MAY support a smaller maximum and MUST report it through the service
interface.  For compatibility with transports limited to 250 octets,
upper layers SHOULD keep data at 250 octets or less.

# Reception {#rx}

A receiving TLE MUST discard a frame unless all of the following hold,
checked in this order:

1. It is a Management Action frame with Category 127 and the OI of
   {{oi}}.
2. Magic is 0x7A.
3. Version equals the receiver's wire version.  Frames discarded for
   this reason SHOULD be counted separately ({{mib}}).
4. SEC is clear, and Type is DATA, ACK, or CTRL.
5. For DATA and CTRL, EP is set; for ACK, TS, PA, and EP are clear.
6. Network ID equals the receiver's, or it is 0xFFFF and the frame is
   DATA.
7. Address 1 is the receiver's address or the broadcast address.
8. The frame is long enough for the header, the optional fields
   indicated by the flags, and the minimum body of its type.

The following are not errors and are handled as stated:

* AR on a group addressed DATA frame, or on a DATA frame with Network
  ID 0xFFFF: no T-ACK is sent.
* HA without AR: HA is ignored.
* The reserved flag 0x80 and reserved CTRL subtypes: ignored.
* DATA from a sender that is not a configured peer: delivered without
  duplicate detection, and, if AR is set, acknowledged immediately
  (deferred acknowledgement needs per-peer state).

Then, by type:

DATA:
: If AR is set, HA is clear, and the frame is addressed to the
  receiver, send an ACK immediately, even if the frame is a duplicate
  ({{rx-ack}}).  If AR and HA are set and the frame is addressed to
  the receiver, schedule a deferred T-ACK, even if the frame is a
  duplicate.  If PA is set, process the piggybacked acknowledgement.
  Process the Epoch field ({{dup}}).  Discard the frame if it is a
  duplicate; otherwise deliver it to the upper layer.

ACK:
: If addressed to the receiver, decide the matching outstanding send
  for each sequence number.

CTRL:
: Process the Epoch field, then as in {{busy}} (Busy) or {{chmove}}
  (Channel move).  Repetitions with the same sequence number are
  processed once.

# Transmission and Acknowledgement

## Send Parameters

For each send the upper layer gives: the destination (a peer or
group); whether acknowledgement is requested (MUST NOT be requested
for group addressed sends); the retry limit (number of attempts after
the first); the lifetime; a 32-bit tag returned unchanged in the
result; and whether to include the Timestamp field.

## Acknowledgement Modes {#modes}

A sender uses one of two modes for acknowledged sends, signalled per
frame by the HA flag.  A receiver MUST support both.

Immediate mode (HA clear):
: The receiver returns a T-ACK as soon as it receives the DATA frame.
  The sender decides delivery from the T-ACK alone.  This mode works
  with any lower layer.

Link-assisted mode (HA set):
: The sender uses the lower layer's transmit status for a fast
  decision, and the receiver returns deferred, aggregated T-ACKs for
  end-to-end confirmation.  A sender MUST NOT use this mode unless
  the lower layer provides transmit status, and SHOULD use it when
  the lower layer does.

## Sender Procedure, Immediate Mode

1. Send the DATA frame with AR set and wait for a T-ACK for T_ack
   plus jitter ({{tack}}).
2. If no T-ACK arrives in time, retransmit with the same sequence
   number and RT set, subject to the window rule of {{dup}}.  By default the interval is T_ack plus jitter
   every time (not increased).  An implementation MAY offer, per
   peer, an increasing interval (for example T_ack, 2*T_ack,
   4*T_ack).
3. Stop when a T-ACK arrives (DELIVERED), when the retry limit is
   reached (NO_ACK), or when the lifetime has passed (EXPIRED).

## Sender Procedure, Link-Assisted Mode

### Attempt

Send the DATA frame with AR and HA set, individually addressed.  Do
not start the T_ack timer; wait for the transmit status.

### Transmit Status

L-ACK failure:
: Make the next attempt immediately with RT set, subject to the retry
  limit, the lifetime, and the window rule of {{dup}}.  RT is needed
  because the receiver may have received the frame and only the
  link-layer Ack was lost.

L-ACK success:
: Wait for a T-ACK for E2E_WAIT ({{e2e}}).  If none arrives, make the
  next attempt with RT set, subject to the same limits.

No status within T_BACKSTOP:
: Treat as L-ACK failure.

### Result {#la-result}

L-ACK success is not proof of delivery: the sender's lower layer can
accept an Ack meant for another station, and the receiving station
can drop the frame after returning the Ack.  Therefore:

* The send is complete only when a T-ACK arrives, the retry limit is
  reached, or the lifetime passes.
* An implementation MAY report DELIVERED at the first L-ACK success
  ("early result"), to match the timing of transports that rely on
  the link layer alone.  If it does, it MUST still complete the send
  as above and MUST count a send whose T-ACK never arrives as a late
  loss ({{mib}}).
* Without early result, DELIVERED is reported when the T-ACK
  arrives.

Early result MUST be configurable.  The default is early result.

With early result, the result is not revised: when the T-ACK never
arrives, the transport keeps retransmitting within the retry limit
and lifetime, counts a late loss if that fails, and issues no further
indication.  A later indication would arrive after the time in which
real-time data is useful, and would add processing to every send for
a case the upper layer cannot act on in time.  An upper layer that
uses early result MUST therefore tolerate the rare loss of data
reported as DELIVERED.  For real-time data this is usually done by
making later messages correct earlier ones (for example, sending the
current state again periodically, or repeating messages whose loss
leaves a lasting effect, such as a MIDI Note Off).  An upper layer
that needs to know about every loss disables early result and waits
for the T-ACK.

## Results {#results}

Each accepted send produces exactly one result:

DELIVERED:
: A T-ACK was received, or, with early result, an L-ACK success was
  reported.

SENT:
: Not acknowledged; the frame was handed to the lower layer.

NO_ACK:
: The retry limit was reached, or a further attempt was not allowed by
  the window rule of {{dup}}, without a T-ACK.  This means "unknown",
  not "not delivered": the data may have arrived and only the
  acknowledgement was lost or late.

EXPIRED:
: The lifetime passed.

TX_FAIL:
: The lower layer refused the frame.  It has not been transmitted, so
  the upper layer can resend at once without creating a duplicate.

The result carries the tag, the number of attempts, the time the send
was requested, and the time of the result.

## Receiver Acknowledgement {#rx-ack}

Immediate T-ACK (HA clear):
: The receiver MUST send the ACK as soon as possible, before
  delivering the data to the upper layer.  It SHOULD send it directly
  from the receive processing.  It MAY combine T-ACKs for several DATA
  frames from the same sender into one ACK frame, but MUST NOT delay a
  T-ACK to do so.

Deferred T-ACK (HA set):
: The receiver keeps, per sender, a list of sequence numbers to
  acknowledge; a number already in the list is not added again.  The
  list is sent as one ACK frame when ACK_DELAY has passed since the
  first entry was added or when it holds ACK_AGG_MAX entries,
  whichever comes first.  If the receiver has no room for the list,
  it MUST send an immediate ACK.

RT in ACK frames:
: An ACK frame MUST have RT set if any DATA frame it acknowledges had
  RT set.  Senders use only T-ACKs without RT as round-trip samples,
  which avoids the retransmission ambiguity described in {{KARN}}.

## Piggybacked Acknowledgement {#piggyback}

When a receiver sends a DATA frame to a peer for which exactly one
deferred T-ACK is pending, and that entry did not carry RT, it MAY put
the sequence number in the PA field and remove it from the list.  It
MUST NOT wait in order to piggyback.  A received PA field is processed
like an ACK frame with n = 1 and RT clear.

## Limits on Outstanding Sends

A TLE MAY have up to W outstanding sends to one peer.  W is
implementation-defined, reported through the service interface, and
SHOULD be at least 4.

If outstanding-send slots are shared among peers, a TLE MUST reserve R
slots (default 2) for peers that have no outstanding send: a peer with
an outstanding send cannot start a new acknowledged send when R or
fewer slots are free.  This keeps unresponsive peers from blocking all
others.

## Unresponsive Peers

A TLE MUST count, per peer, consecutive NO_ACK results and reset the
count when a T-ACK arrives.  When the count reaches a value set by the
upper layer, it signals PEER_UNRESPONSIVE once; when a T-ACK arrives
afterwards, it signals PEER_RESPONSIVE.  What to do is decided by the
upper layer.

# Duplicate Detection and Sender Epoch {#dup}

Each sender has one sequence number space for all DATA and CTRL frames
it sends, to all destinations.  A receiver keeps, per configured peer,
one duplicate record for DATA and CTRL frames from that peer
(individually and group addressed): a flag "valid", the highest
sequence number received (LAST), and a 32-bit bitmap (BITS) in which
bit k means that LAST - k was received.  Sequence numbers are compared
with serial number arithmetic modulo 2^16 {{RFC1982}}: the difference
d = SEQ - LAST is taken as a signed 16-bit value (-32768 to 32767).
A received frame is processed as follows:

~~~ pseudocode
if not valid:
    valid = true; LAST = SEQ; BITS = 1
    return NEW
d = (SEQ - LAST) as signed 16-bit
if d > 0:
    BITS = (d < 32) ? ((BITS << d) | 1) : 1   (32 bits kept)
    LAST = SEQ
    return NEW
if d == 0:
    return DUPLICATE
k = -d
if k < 32:
    if BITS bit k is set: return DUPLICATE
    set BITS bit k
    return NEW
# more than the window behind: start of a new exchange
LAST = SEQ; BITS = 1
return NEW
~~~
{: title="Duplicate Record"}

The last case accepts a frame that is far behind as new, so that a
sender whose sequence numbers jumped back for an unknown reason is not
silenced for up to 32768 frames.  It would also accept an old
retransmission as new.  To prevent that, a sender MUST NOT make an
attempt after the first for a DATA frame once it has assigned more
than 32 newer sequence numbers (to any destination); the send then
ends with NO_ACK.  Since the receiver has seen no number newer than
the sender's latest, every retransmission falls inside the window.
With the default T_ack, a retransmission is due within about 1 ms,
so this limit matters only for senders that assign more than about
30 numbers per millisecond.

A TLE chooses its epoch at random at each start and MUST NOT store it
in non-volatile memory.  When a receiver sees a different epoch from a
known sender, it MUST set the duplicate record for that sender to not
valid before processing the frame, and signal PEER_RESTARTED.

Without the epoch, a restarted sender whose new sequence numbers fall
in the previous window (about 0.05% of restarts) would lose up to 32
frames as duplicates.  With it, this happens only if the epoch also
matches (1/256 of those cases).

Frames from before a restart are not given an epoch check of their
own; ACK frames carry no epoch, and nothing is added for this, so that
no octets or processing are spent on it.  Instead, a TLE MUST NOT send
its first frame after a start earlier than T_BACKSTOP after the last
frame sent before that start.  Every frame and every T-ACK of the
previous start has then either arrived or been lost: T-ACKs are sent
at most ACK_DELAY after the DATA frame, and a sender waits at most
T_BACKSTOP for transmit status.  An old-epoch frame therefore cannot
arrive after a new-epoch frame, and a late ACK from before the restart
cannot match a new send.  Restarting a device normally takes longer
than T_BACKSTOP; an implementation that can stop and start the TLE
without restarting the device has to wait.

# Timing

## Clock {#clock}

All timers use one internal microsecond clock, which MUST NOT go
backwards.  If an implementation detects that its time source went
backwards, it MUST treat the step as time during which the clock was
stopped (internal time does not go back), re-arm its timers, and
signal CLOCK_BACK.  To detect this, it MUST read the time periodically
by a means that does not depend on that time source.

## T_ack and Jitter {#tack}

The default T_ack is 800 microseconds and can be set by the upper
layer.  An implementation MAY adapt T_ack per peer from round-trip
samples (smoothed round-trip time plus four times its variation, as in
{{RFC6298}}), within configured bounds.

Each wait for a T-ACK in immediate mode is extended by a uniformly
distributed random value between 0 and T_ack/4, so that senders that
failed together do not retransmit together.  Jitter MAY be disabled
for testing.

## E2E_WAIT {#e2e}

In link-assisted mode, the wait from L-ACK success to T-ACK is: a
configured fixed value if set; otherwise, per peer, the smoothed time
from L-ACK success to T-ACK plus four times its variation plus 500
microseconds, bounded below by ACK_DELAY + 500 microseconds and above
by 30 ms; before the first sample, ACK_DELAY + 4000 microseconds.
Samples are taken only from first attempts acknowledged without RT.

## Receiver Busy {#busy}

T-ACKs are returned by software, so a receiver whose processing is
suspended (for example while writing non-volatile memory) returns
none.  The longest suspension that does not cause NO_ACK in immediate
mode is T_ack * (retry limit + 1), about 3.2 ms with the defaults.
Upper layers SHOULD perform long suspensions when not communicating.

Before an unavoidable suspension, a TLE MAY send a group addressed
Busy with the duration (default 2 repetitions, same sequence number),
and a Busy with 0 when it ends.  The duration MUST NOT exceed BUSY_MAX
(1000 ms); a longer suspension is announced again before the previous
duration ends.  A receiver MUST treat a larger value as BUSY_MAX.  A TLE MUST process Busy: on a non-zero
duration, it MUST defer attempts to that peer until the duration ends,
a Busy with 0 arrives, or a DATA frame arrives from that peer.
Deferred time is not counted as attempts; lifetimes still apply.  The
announcement is signalled as PEER_BUSY.

## Transmit Refusal

If the lower layer keeps refusing transmissions for longer than a
configured time (default 1 s), the TLE signals TX_REFUSED, separately
from short refusals.  An implementation SHOULD offer a means to
restart the lower layer; when to use it is decided by the upper layer.

# Channel Management

A TLE MUST provide means to set the channel and to read the current
channel.

## Channel Move {#chmove}

On request, a TLE sends a group addressed Channel move with the new
channel and the delay, repeated a number of times chosen by the upper
layer (default 3) with the same sequence number, and moves itself
after the delay.  A receiving TLE signals CH_MOVE_ANNOUNCED.  Whether
to move is decided by the upper layer; by default the receiver moves
after the delay, and the upper layer can disable this.

## Channel Survey

A TLE MAY offer a survey that reports, for a given channel and dwell
time, the fraction of time occupied by received frames.

# Abstract Service Interface

The service is described by abstract primitives.  How they are
realised (calls, callbacks, queues) is implementation-specific.

DATA.request:
: destination, data, acknowledgement (yes/no), retry limit, lifetime,
  tag, timestamp (yes/no).  Returns accepted, or refused (invalid
  argument, too long, full, lower layer refused).

DATA.confirm:
: tag, result ({{results}}), attempts, request time, result time.
  Issued exactly once per accepted request.

DATA.indication:
: source, group addressed (yes/no), data, sequence number, RSSI,
  receive time, timestamp (if present).

EVENT.indication:
: event, peer (if any), value.  Events: CH_MOVE_ANNOUNCED, CH_CHANGED,
  STALL_SUSPECTED (the lower layer has not completed a transmission
  for a configured time), TX_REFUSED, CLOCK_BACK, PEER_UNRESPONSIVE,
  PEER_RESPONSIVE, PEER_RESTARTED, PEER_BUSY.

Control:
: START, STOP (releases the radio), PEER add/remove with per-peer
  options, CHANNEL set/move/survey, BUSY announce.

Information:
: LIMITS (maximum data length, W, maximum peers), STATS (entity and
  per-peer statistics, per-peer state, reset of "since connection"
  counters), EVENTLOG.

Table sizes are fixed when the implementation is built; a TLE SHOULD
NOT allocate memory dynamically during operation.

# Management Information {#mib}

A TLE SHOULD keep, per peer, counters "since start" and "since
connection" (reset when the peer is added again, restarts, or on
request): acknowledged sends started, delivered on the first attempt,
delivered, NO_ACK, EXPIRED, TX_FAIL; the distribution of the attempt
on which the T-ACK arrived; in link-assisted mode, L-ACK successes not
confirmed by a T-ACK and late losses; DATA frames received,
duplicates, and RSSI minimum, mean, and maximum; the number and last
time of PEER_UNRESPONSIVE; and the number of restarts detected.  It
SHOULD also keep, for the entity, the number of frames discarded
because of a different wire version, and the number of sends ended by
the window rule of {{dup}}.
Retransmission hides degradation (the delivery ratio stays at 100%
while the first-attempt ratio falls); these counters make it visible.

A TLE SHOULD keep the most recent events (time, event, peer, value) in
a fixed-size ring, so that the upper layer can read the state of
devices without a wired console.

# Protocol Constants

| Name | Value |
|---|---|
| Magic | 0x7A |
| Wire version (Version field) | 0x04 |
| OI | 32:22:E5 (provisional) |
| Network ID "any" | 0xFFFF |
| Maximum data length | 1400 octets (implementations may report less) |
| T_ack default | 800 microseconds |
| Jitter | 0 to T_ack/4, uniform |
| Retry limit, suggested default | 3 |
| ACK_DELAY | 2000 microseconds |
| ACK_AGG_MAX | 8 |
| E2E_WAIT initial | ACK_DELAY + 4000 microseconds |
| E2E_WAIT bounds | ACK_DELAY + 500 microseconds to 30 ms |
| T_BACKSTOP | 30 ms |
| Duplicate window | 32 |
| BUSY_MAX | 1000 ms |
| W, recommended minimum | 4 |
| R default | 2 |
| Busy repetitions default | 2 |
| Channel move repetitions default | 3 |
| Transmit refusal time default | 1 s |
{: title="Constants and Defaults"}

# Implementation Status {#impl-status}
{:removeInRFC="true"}

This section records the status of known implementations of the
protocol defined by this specification at the time of posting, as
described in {{RFC7942}}.

Reference implementation:
: A C99 core with no operating system dependency, and a hardware
  abstraction layer for ESP32-C6 and ESP32-S3 (ESP-IDF 5.5.4; Arduino
  esp32 core 3.3.8).  The ESP32 layer uses non-public Wi-Fi driver
  functions for reception and is therefore pinned to that ESP-IDF
  version and those chips; this does not affect the protocol.

Upper layer:
: A MIDI link protocol {{MIMUZ-LINK}} runs on the reference
  implementation as an alternative to {{ESPNOW}}.  In four
  alternating runs within 15 minutes (one channel, one bridge and
  three nearby clients, application-level ping round trip;
  ta-link 26,799 pings in 5 windows, ESP-NOW 42,789 pings in 8
  windows), the mean of the window medians was 1.578 to 1.579 ms
  against 1.593 to 1.595 ms for ESP-NOW, and of the 95th percentiles
  2.06 to 2.12 ms against 2.19 to 2.30 ms, with no lost pings in
  either.  These are measurements of one setup, not a general
  comparison.

Conformance:
: The reference implementation sends and accepts Version 0x04 only,
  discards frames with SEC set, applies the reception checks of
  {{rx}}, and always uses the 0.1.4 addressing (Address 1 =
  destination; Address 3 = sender or broadcast).

Maturity:
: Experimental; one implementation; no interoperability testing yet.

# Security Considerations {#security}

This version has no authentication, integrity protection, or
confidentiality.  Any station in radio range can read all traffic and
can transmit frames that receivers accept.  In particular:

* Injection: forged DATA frames are delivered to the upper layer.  For
  a MIDI application this means an attacker can play or stop notes.
* Forged T-ACKs: a forged ACK makes the sender report DELIVERED for
  data that was not received, hiding loss.
* Forged control: a forged Channel move can move receivers that follow
  it automatically to another channel; a forged Busy can make senders
  defer traffic to a peer for up to 1 second per frame (BUSY_MAX).
  CTRL frames are not accepted across Network IDs.  Both are
  denial-of-service vectors.  Upper layers SHOULD disable automatic
  channel following where this matters.
* Forged epoch: a frame with a sender's address and a new epoch resets
  that sender's duplicate record.
* Replay: recorded DATA frames are accepted again once they fall out of
  the duplicate window or after an epoch change.
* Jamming and congestion of the shared 2.4 GHz band cannot be
  prevented by any protocol at this layer.

ta-link deliberately defines no security mechanism, and none is
planned.  Per-frame authentication would add octets and processing to
every frame and key management to every device, which works against
the purpose of a minimal low-latency transport.  The SEC flag remains
reserved only so that a frame carrying an unknown extension is
discarded.

Applicability: ta-link is intended for uses where these risks are
acceptable, for example musical performance data.  It MUST NOT be
used where loss, disclosure, or forgery of the data can cause harm to
people or property, for example safety-related control, access
control, payment, or personal data.  An upper layer that needs
protection has to provide it end to end itself, and accepts the
resulting cost.

Privacy: devices use their fixed MAC addresses, which allows tracking.
Implementations MAY use locally administered addresses {{IEEE802c}}.

# Regulatory and Coexistence Considerations

ta-link transmits in unlicensed bands shared with Wi-Fi and other
users.  Implementations MUST follow local regulations (permitted
channels and power), and upper layers SHOULD limit their offered load:
immediate mode with many senders and high rates can collapse under its
own retransmissions.

# IANA Considerations

This document has no IANA actions.  The Organization Identifier is a
locally administered IEEE value ({{oi}}) and is not managed by IANA.

--- back

# Example Frames

Sender 02:00:00:00:00:01 to 02:00:00:00:00:02, Network ID 0x4D4C,
sequence 0x1234, epoch 0x5A, data 90 3C 64 (MIDI Note On),
link-assisted mode:

~~~
D0 00 00 00              Frame Control, Duration
02 00 00 00 00 02        Address 1 = destination
02 00 00 00 00 01        Address 2 = sender
02 00 00 00 00 01        Address 3 = sender
xx xx                    Sequence Control
7F 32 22 E5              Category 127, OI
7A 04 01 61 4C 4D 34 12  Magic, Version, DATA, AR|EP|HA, Net, Seq
5A                       Epoch
90 3C 64                 Data
~~~

Deferred ACK for two DATA frames (Address 1 = 02:00:00:00:00:01,
Address 2 = Address 3 = 02:00:00:00:00:02):

~~~
7F 32 22 E5
7A 04 02 00 4C 4D 00 00  Magic, Version, ACK, no flags, Net, Seq 0
02 34 12 35 12           Count 2, 0x1234, 0x1235
~~~

Group addressed Busy of 14 ms (Address 1 = Address 3 = broadcast):

~~~
7F 32 22 E5
7A 04 03 20 4C 4D 36 12  CTRL, EP, Seq 0x1236
5A 02 0E 00              Epoch, Busy, 14 ms
~~~

# Design Rationale and Impact on the Upper Layer

| Decision | Benefit to the upper layer | Cost or caution |
|---|---|---|
| Destination only in Address 1 (new in 0.1.4) | 6 octets (8 microseconds at 6 Mbit/s) shorter; round-trip median about 15 to 20 microseconds lower | Not interoperable with 0.1.3; all devices must be updated together |
| All individually addressed frames use Address 1 = destination (new in 0.1.4) | The link layer recovers lost frames within microseconds | Link-layer retries use airtime that the transport does not count |
| Address 3 = sender (individual), broadcast (group) | Matches what common 802.11 implementations expect: some drop group addressed Action frames whose Address 3 is not the wildcard, some handle individual frames faster when Address 3 is the sender | Receivers must not use Address 3 |
| Link-assisted mode with deferred T-ACK (new in 0.1.4) | Same timing as link-layer-only transports; does not collapse under load; in a stress test (two senders, about 4,000 frames per second), the delivered count matched the received count | One extra ACK frame about 2 ms later; false link successes cause retransmissions (2 to 3% of sends at about 1,000 frames per second, about 7% at about 4,000) |
| T-ACK required after L-ACK success | Losses after the link layer are recovered | With early result, recovery is internal; unrecovered cases are only counted |
| Immediate mode kept | Works without transmit status | Can collapse under heavy load |
| T_ack 800 microseconds, interval not increased | Fast recovery (about 0.8 ms per retry) | The upper layer limits load |
| Jitter | Senders that failed together do not collide again | +0.1 ms average on retries |
| NO_ACK means unknown | - | Resending after NO_ACK may create a duplicate (discarded) |
| No security mechanism | Shortest frames and simplest implementations | Not for uses where forgery or disclosure causes harm; an upper layer that needs protection provides it |
| No ordering | A retry does not delay later data | The upper layer reorders if needed |
| W per peer, R reserved slots | Fixed memory; unresponsive peers do not block others | "Full" refusals when many peers are slow |
| Sender epoch | No loss after a peer restart; restarts are signalled | 1 octet per DATA and CTRL |
| Busy announcement | Sends during a suspension are deferred, not wasted | Only peers that hear it benefit |
| Clock treated as stopped when it goes back | Operation continues after a time-source fault | Internal time differs from the source |
| Statistics and event log | Hidden degradation and remote state become visible | About 3 KB for 16 peers |
{: title="Design Decisions"}

# Alternatives Not Adopted

* IP and UDP over 802.11: see {{why-not-ip}}.
* Group addressing for all frames with transport ACKs only (0.1.1 to
  0.1.3): spurious retransmissions accumulated under congestion and
  throughput collapsed.
* Trusting L-ACK success alone: undetected losses were measured (0.2
  to 0.4% on a MIDI link at about 200 frames per second; about 11% of
  about 42,000 sends with two senders at about 4,000 frames per
  second).  The cause found was that one 802.11 implementation
  accepted an Ack sent to another station.
* Destination in Address 3 (0.1.2): longer processing in some lower
  layers.
* Destination field after the OI (0.1.3): duplicates Address 1.
* Short addresses assigned at join time: assignment is policy.
* Increasing retry interval by default: 12 ms instead of 3.2 ms to give
  up after 3 retries; kept as an option.
* In-order delivery: one retry would delay all later data.
* ACK_DELAY near 0: more ACK frames, collapse under load.

# Open Issues

1. The Organization Identifier: a locally administered value is not
   sanctioned by {{IEEE802c}} as an OI.  Options: a Company ID from
   the IEEE Registration Authority, or an IANA-assigned value under an
   IANA OUI.  Until then the value is for experiments only.
2. Power saving (wake windows) and retries to sleeping peers.
3. Per-peer PHY rate.
4. A second implementation on a general-purpose OS (monitor mode with
   frame injection) and interoperability tests.
5. Reliability of group addressed data.
6. Rules for accepting more than one wire version.
7. Minimum common statistics.
8. Flow control when the lower layer's transmit queue is full.
9. Coexistence with association to an access point.
10. Conformance of Vendor Specific (Category 127) Action frames between
    unassociated stations: IEEE 802.11 may treat them as Class 3
    frames, and some implementations may discard them from unknown
    stations (to be verified).
    Alternatives: the Vendor Specific Public Action frame (Category 4,
    Action 9), or OCB.  Also the value of Address 3 for individually
    addressed frames (sender or wildcard BSSID).  This is a concern,
    not a decision: it is to be settled by tests with other 802.11
    implementations, not by one platform, and may lead to a new wire
    version ({{oi}}).
11. Retransmission budget and back-off under congestion ({{RFC8085}}).
12. Venue: the IETF stream or the Independent Submission stream.

# Change Log
{:removeInRFC="true"}

0.1.1 (2026-12-20):
: First private draft.

0.1.2 (2026-12-20):
: Epoch, jitter, receiver busy, transmit refusal, statistics, event
  log.

0.1.3 (2026-12-20):
: Destination moved from Address 3 to a field after the OI.

0.1.4 (2026-12-21, draft-00):
: Destination field removed; destination is Address 1.  All
  individually addressed frames use Address 1 = destination; group
  addressed frames use Address 3 = broadcast.  HA flag and
  link-assisted mode with deferred, aggregated T-ACK and early result.
  Wire version 4 (0x04) defined independently of the specification
  version; exact match required.  Driver
  details removed; requirements on the 802.11 implementation stated
  separately.  Motivation for not using IP and UDP added.  Reception
  checks, Network ID 0xFFFF limited to DATA without acknowledgement,
  duplicate record in pseudocode with a retransmission window rule,
  and BUSY_MAX added after review.  Security mechanisms declared out
  of scope, with an applicability statement.  Upper-layer behaviour
  with early result, and the restart quiet time, added.  First
  version in Internet-Draft format.

# Acknowledgments
{:numbered="false"}

ESP-NOW {{ESPNOW}} showed that a connectionless low-latency transport
directly over 802.11 is valuable for musical instruments, and ta-link
builds on that experience; the wish to offer such a transport under
open terms, unlike licensed technologies such as Bluetooth, is the
origin of this work.

This protocol was designed and implemented with the help of an AI
coding assistant.
