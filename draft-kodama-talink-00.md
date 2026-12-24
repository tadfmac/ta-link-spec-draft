---
title: "ta-link: A Low-Latency Connectionless Transport for Short-Range Radio Links"
abbrev: "ta-link"
category: exp
docname: draft-kodama-talink-00
submissiontype: IETF
ipr: trust200902
v: 3
date: 2026-12-24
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
  SP800-232:
    title: "Ascon-Based Lightweight Cryptography Standards for Constrained Devices"
    author:
      org: National Institute of Standards and Technology
    date: 2025-08
    seriesinfo:
      NIST Special Publication: 800-232
    target: https://doi.org/10.6028/NIST.SP.800-232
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
  RFC4086:
  RFC6295:
  RFC6298:
  RFC6973:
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
carries small datagrams between nearby devices over a short-range
radio link with low latency.  This document defines its operation
over IEEE 802.11, using Action frames of the Vendor Specific category
without association to an access point; other lower layers may be
defined later.  It defines the frame format,
addressing, transport-level acknowledgement and retransmission with a
per-send retry limit and lifetime, duplicate detection across sender
restarts, channel move and receiver busy announcements, optional
authenticated encryption of individually addressed frames with
Ascon-AEAD128, and an abstract service interface.  The protocol does not depend on any
particular chip, driver, or operating system; what it needs from the
lower layer is stated as a set of requirements.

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

ta-link is meant for short-range radio links in general, not only for
802.11.  This document defines it over IEEE 802.11, the only lower
layer defined so far, and identifies the parts that depend on 802.11
({{scope}}), so that other lower layers can be defined later without
changing the rest.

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
round-trip times as low as the radio allows, on widely available
low-cost hardware, which anyone can implement and ship without
membership in a closed organisation or per-product fees.  Each
existing option misses at least one of these conditions:

* Open, but over IP: RTP-MIDI {{RFC6295}} and Network MIDI 2.0 (UDP)
  {{NMIDI2}}.  Both need an IP network (see below).  Network MIDI 2.0
  adds retransmission requests and forward error correction above UDP.
* Open, but a MAC only: the IEEE 802.15.4 MAC {{IEEE802.15.4}} is
  connectionless and openly available, but it is a medium access
  layer, not a transport: it has no per-message lifetime and no
  duplicate detection across restarts, and it leaves key management
  to upper layers.  The protocols commonly used above it for device
  control, Thread and Zigbee, are licensed to their members.
  ta-link could use it as a lower layer ({{scope}}).
* Low latency, but closed or restricted: Bluetooth Low Energy (used by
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
* Low latency, but proprietary: {{ESPNOW}} and similar vendor
  transports.  Implementations by others exist, but they reproduce an
  undocumented format without the vendor's terms and can stop working
  when the vendor changes it.

The closest openly published specification found over raw 802.11 is
{{WFB-NG}}, which carries broadcast data with forward error
correction for long-range video; it has no acknowledgement or
retransmission and does not address this use case.

Using IP {{RFC791}} and UDP {{RFC768}} over 802.11 instead adds
latency and lacks needed transport semantics, for the following
reasons:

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
   ta-link fields that replace them are 12 octets (Category, OI,
   header, and Epoch), a saving of about 32 microseconds per frame,
   which is small compared with the preamble and channel access.

ta-link therefore sits directly on the link layer (in this document,
the 802.11 MAC) and provides only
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
: The link layer and physical layer that transmit and receive the
  frames.  In this document, the IEEE 802.11 MAC and PHY
  {{IEEE802.11}}.

Link address:
: A 48-bit address that identifies a station on the lower layer.  Over
  802.11, it is the MAC address.

Peer:
: Another TLE, identified by its link address.

Individually addressed frame:
: A frame whose destination is the link address of one peer (over
  802.11, Address 1).

Group addressed frame:
: A frame whose destination is the broadcast address
  FF:FF:FF:FF:FF:FF.

Link-layer acknowledgement (L-ACK):
: An acknowledgement returned by the receiving station's link layer
  for an individually addressed frame; over 802.11, the Ack frame.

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

Protected frame:
: A frame with the SEC flag set, whose content is encrypted and
  authenticated ({{sec}}).

Session:
: The keys and state that two TLEs share for protected frames, set up
  by a handshake from a long-term key ({{sec-handshake}}).

Long-term key:
: A 128-bit secret given by the upper layer for one peer, from which
  sessions are derived.  It is never used directly to protect frames.

## Versions {#versions}

Three numbers are used, and they are independent of each other:

Specification version:
: The version of this specification as a document.  This document is
  specification version 0.1.8.  Earlier private drafts called "v0.1"
  to "v0.3" are 0.1.1 to 0.1.3.

Wire version:
: The value carried in the Version field of every frame ({{header}}).
  **This specification defines wire version 1 (0x01).**  Each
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

Specification versions 0.1.7 and earlier used another frame format, with
other values in their version field; the differences are listed in the
Change Log.  They do not interoperate with this version, and their
frames are discarded by the reception checks ({{rx}}).

Because this protocol is experimental, a receiver accepts only its
own wire version ({{rx}}), and a peer with another wire version
appears unresponsive.  To make this case visible, receivers count
such frames separately ({{mib}}).  Rules for accepting several wire
versions may be defined in a later specification.

# Architecture and Scope {#scope}

~~~ ascii-art
+-------------------------------+
| upper layer (policy)          |  e.g., MIDI link protocol
+-------------------------------+
| ta-link entity                |  frames, ACK/retry, duplicates,
| (this document)               |  channel, events
+-------------------------------+
| lower layer                   |  requirements in Section 3;
| (this document: IEEE 802.11)  |  this document defines 802.11
+-------------------------------+
~~~
{: title="Layering"}

Only the following parts of this document depend on 802.11: the
requirements of {{lower-80211}}; the MAC header ({{machdr}}) and the
Category and OI ({{oi}}); the form of reception checks 1 and 6
({{rx}}); channel numbers; the defaults in {{constants}} that depend
on the PHY rate (T_ack and the values derived from it) and the
maximum data length; and the example frames ({{examples}}).  The
ta-link header and everything that follows it in a frame, and the
procedures for acknowledgement, retransmission, duplicate detection,
timing, channel moves, busy announcements, and SEC, do not depend on
802.11.

A specification of ta-link over another lower layer would state: how
ta-link frames are carried and distinguished from other traffic; how
the 48-bit link addresses of the sender and the destination are
carried; the maximum frame length; whether link-layer
acknowledgements and transmit status are available; how channels are
numbered; and the defaults that depend on the PHY rate.

ta-link aims at the lowest latency that the lower layer allows.  The
latency achieved depends on the lower layer: a slower one, such as
IEEE 802.15.4 at 250 kbit/s, provides the same service with longer
round trips.  This document sets no latency bound, because what is
acceptable depends on the application.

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
* optional authentication and encryption of individually addressed
  frames, per peer;
* per-peer statistics and an event log.

The upper layer decides: which peers to communicate with; which
channel to use and when to move; which data requests acknowledgement;
retry limits and lifetimes; the maximum number of peers; which peers
require protection; and what to do when a peer stops responding or
the lower layer refuses transmission.

ta-link does not guarantee in-order delivery.  A retransmitted DATA
frame can arrive after a later one.  An upper layer that needs order
uses the sequence number in the receive indication.

Out of scope: peer discovery and pairing, channel selection policy,
and how long-term keys are agreed or distributed ({{sec-keys}}).

# Requirements on the Lower Layer {#lower}

A TLE needs the following from the lower layer.  How they are obtained
is implementation-specific.

1. Transmit: send a ta-link frame to the link address of one peer or
   to the broadcast address, on the current channel, at a PHY rate
   chosen by the implementation.
2. Error detection: discard frames in which the lower layer detects
   errors (over 802.11, by the FCS), so that they are not delivered.
3. Receive: deliver received ta-link frames whose destination is the
   station's own link address or the broadcast address, with the
   sender's link address, the received signal strength (RSSI, dBm),
   the receive time, and the exact length of the frame, without any
   padding.  The length of the data, the number of sequence numbers in
   an ACK frame, and the position of the tag of a protected frame are
   derived from it.
4. Channel: set and report the operating channel.
5. Clock: provide a time in microseconds ({{clock}}).
6. Transmit status (OPTIONAL): report, for each individually addressed
   frame, whether an L-ACK was received.  This is needed for the
   link-assisted acknowledgement mode ({{modes}}).
7. Operation without association: send and receive without
   association or connection setup with any other station.
8. Random numbers (only for {{sec}}): random values suitable for
   cryptographic use {{RFC4086}}.

A report of L-ACK success does not prove that the receiving TLE got
the frame ({{la-result}}).

Implementations that need non-public functions of a particular driver
to meet these requirements confine that dependency to their own
hardware abstraction layer.  Such a dependency does not change the
frame format or the procedures in this document.

## IEEE 802.11 {#lower-80211}

Over 802.11:

* A ta-link frame is an 802.11 Action frame with the Address 1,
  Address 2, and Address 3 values given in {{machdr}} and the
  Category and OI of {{oi}}.  The sender is Address 2.
* Received Vendor Specific Action frames with the OI of {{oi}} whose
  Address 1 is the station's own address or the broadcast address are
  delivered.
* Individually addressed frames use the 802.11 acknowledgement
  procedure (the receiver returns an Ack; the transmitter MAY
  retransmit at the link layer).
* Frames are sent and received without association to an access
  point.
* Channels are 802.11 channel numbers.

# Frame Format

## Conventions

Multi-octet fields of the ta-link header and bodies are little-endian
(least significant octet first), unlike most IETF protocols; this
matches the byte order of the 802.11 MAC header.  Fields of the 802.11
MAC header follow {{IEEE802.11}}.  Flags are given as bit masks.

## Overview

This section gives the frame as carried over 802.11.  The ta-link
header and the fields that follow it are the same over any lower
layer.

~~~ ascii-art
+------------+----------+----+---------+----------+------+-----+
| MAC header | Category | OI | ta-link | optional | body | FCS |
|     24     |    1     | 3  | hdr 7   |  0..7    |      |  4  |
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
not guaranteed; frames of another protocol that happens to use the same
value are discarded only if they fail the checks of {{rx}}.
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
|    Version    |     Type      |     Flags     | Network ID    |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
| Net ID (cont.)|        Sequence (LE)          |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
~~~
{: title="ta-link Header"}

The header is 7 octets long.  It has no field that identifies ta-link:
the lower layer does that (over 802.11, the OI).

Version:
: The wire version ({{versions}}).  This specification: 0x01.  A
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
  start.  In an ACK frame, this field is the first acknowledged
  sequence number ({{ack-body}}); in a protected ACK frame, it carries
  the ACK counter ({{sec-format}}).

## Flags {#flags}

| Mask | Name | Meaning |
|---|---|---|
| 0x01 | AR | Acknowledgement requested. DATA only, individually addressed only |
| 0x02 | TS | Timestamp field present |
| 0x04 | PA | Piggybacked ACK field present |
| 0x08 | RT | DATA: this attempt is a retransmission. ACK: an acknowledged DATA carried RT |
| 0x10 | SEC | Protected frame ({{sec}}). Individually addressed only |
| 0x20 | - | Reserved, as 0x80 |
| 0x40 | HA | DATA with AR only: link-assisted mode ({{modes}}) |
| 0x80 | - | Reserved. MUST be 0 on send; ignored on receipt (but covered by the authentication of protected frames) |
{: title="Flags"}

Because receivers ignore reserved flags, a flag that adds a field to the
frame cannot be introduced without a new wire version.

## Optional Fields

DATA and CTRL frames carry the following fields after the header, in
this order.  Timestamp and Piggybacked ACK are present when their flags
are set; Epoch is always present:

| Field | Flag | Octets | Content |
|---|---|---|---|
| Timestamp | TS | 4 | Sender clock when the send was requested, microseconds, modulo 2^32 |
| Piggybacked ACK | PA | 2 | Sequence number of one DATA frame from the destination being acknowledged |
| Epoch | - | 1 | Sender epoch ({{dup}}) |
{: title="Optional Fields"}

In a protected frame, the SEC field ({{sec-format}}) comes first,
and the optional fields are encrypted together with the body.

ACK frames MUST NOT carry any of these fields, and TS and PA MUST be 0
in them.  Receivers discard ACK frames with TS or PA set ({{rx}}).

## Bodies

### DATA

Upper-layer data follows the optional fields.  Its length is given by
the frame length.

### ACK {#ack-body}

An ACK frame acknowledges n DATA frames (n is 1 or more).  It is
individually addressed to their sender.

* Without SEC, the Sequence field of the header is the first
  acknowledged sequence number, and the other n - 1 follow the header,
  2 octets each.  An ACK frame for one DATA frame is therefore the
  header alone.
* In a protected ACK frame, the Sequence field carries the ACK counter
  ({{sec-format}}), and all n sequence numbers are in the encrypted
  body, 2 octets each.

n follows from the frame length.  Receivers discard an ACK frame if the
length of the list is not a multiple of 2 octets, or if a protected ACK
frame has an empty list.  Receivers MUST accept n up to at least 8.

### CTRL

After the Epoch field: a Subtype octet and its body.

| Subtype | Name | Body |
|---|---|---|
| 0x01 | Channel move | New channel (1 octet), delay until the move in ms (2) |
| 0x02 | Busy | Time in ms during which the sender cannot return acknowledgements (2); 0 means available again |
| 0x03 | SEC Init | Suite (1), Key ID (1), initiator random (16) ({{sec-handshake}}) |
| 0x04 | SEC Resp | Suite (1), Key ID (1), Session ID (1), responder random (16), confirmation (16) |
| 0x05 | SEC Fin | Empty; always sent as a protected frame |
{: title="CTRL Subtypes"}

Other subtypes are reserved and ignored on receipt.

## Length

The maximum upper-layer data length is 1400 octets.  An implementation
MAY support a smaller maximum and MUST report it through the service
interface.  For compatibility with transports limited to 250 octets,
upper layers SHOULD keep data at 250 octets or less.  In a protected
frame, the maximum is reduced by the SEC field and the tag (11 octets
with suite 0x01, 19 with suite 0x02).

# Reception {#rx}

A receiving TLE MUST discard a frame unless all of the following hold,
checked in this order:

1. It is a ta-link frame of the lower layer: over 802.11, a
   Management Action frame with Category 127 and the OI of {{oi}}.
2. Version equals the receiver's wire version.  Frames discarded for
   this reason SHOULD be counted separately ({{mib}}).
3. Type is DATA, ACK, or CTRL.  If SEC is set, the receiver
   implements {{sec}}.
4. For ACK, TS and PA are clear.
5. Network ID equals the receiver's, or it is 0xFFFF and the frame is
   DATA.
6. The destination (over 802.11, Address 1) is the receiver's link
   address or the broadcast address.  If SEC is set, the destination
   is the receiver's link address.
7. The frame is long enough for the header, the optional fields
   indicated by the flags, the Epoch field of DATA and CTRL, and the
   minimum body of its type; if SEC is set, also for the SEC field and
   the tag.  For ACK, the list has a valid length ({{ack-body}}).
8. If SEC is set: the frame passes verification and is decrypted as
   in {{sec-rx}}.  Check 7 is then applied to the decrypted content.
9. If SEC is clear and the sender is a peer that requires protection
   ({{sec-policy}}): the frame is a group addressed DATA frame, or a
   CTRL frame with subtype SEC Init or SEC Resp.

The following are not errors and are handled as stated:

* AR on a group addressed DATA frame, or on a DATA frame with Network
  ID 0xFFFF: no T-ACK is sent.
* HA without AR: HA is ignored.
* The reserved flags 0x20 and 0x80 and reserved CTRL subtypes: ignored.
* DATA from a sender that is not a configured peer: delivered without
  duplicate detection, and, if AR is set, acknowledged immediately
  (deferred acknowledgement needs per-peer state).
* A group addressed DATA frame without SEC from a peer that requires
  protection: delivered without duplicate detection (the duplicate
  record of that peer holds 32-bit counters, {{dup}}), and the
  indication says that it was not protected.  The upper layer decides
  whether to use it.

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
: Process the Epoch field, then as in {{busy}} (Busy), {{chmove}}
  (Channel move), or {{sec-handshake}} (SEC Init, Resp, and Fin).
  Repetitions with the same sequence number are processed once.  For
  SEC Init and SEC Resp from a peer that requires protection, the
  Epoch field and duplicate detection are not processed
  ({{sec-handshake}}).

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

For protected frames ({{sec}}), the record compares the 32-bit counter
instead of the Sequence field (d is taken as a signed 32-bit value),
and the last case discards the frame as a replay instead of accepting
it: within a session the counter of a sender never goes back, and a
new session resets the record.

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
announcement is signalled as PEER_BUSY.  To a peer that requires
protection ({{sec-policy}}), Busy is sent individually addressed and
protected, one frame per such peer.

## Transmit Refusal

If the lower layer keeps refusing transmissions for longer than a
configured time (default 1 s), the TLE signals TX_REFUSED, separately
from short refusals.  An implementation SHOULD offer a means to
restart the lower layer; when to use it is decided by the upper layer.

# Channel Management

A TLE MUST provide means to set the channel and to read the current
channel.  Channel numbers are those of the lower layer (over 802.11,
802.11 channel numbers).

## Channel Move {#chmove}

On request, a TLE sends a group addressed Channel move with the new
channel and the delay, repeated a number of times chosen by the upper
layer (default 3) with the same sequence number, and moves itself
after the delay.  A receiving TLE signals CH_MOVE_ANNOUNCED.  Whether
to move is decided by the upper layer; by default the receiver moves
after the delay, and the upper layer can disable this.  To a peer
that requires protection ({{sec-policy}}), Channel move is sent
individually addressed and protected, one frame per such peer.

## Channel Survey

A TLE MAY offer a survey that reports, for a given channel and dwell
time, the fraction of time occupied by received frames.

# Authenticated Encryption (SEC) {#sec}

SEC protects the individually addressed frames between two TLEs that
share a long-term key.  It is optional: a TLE MAY implement it, and
the upper layer chooses per peer whether to use it ({{sec-policy}}).
A TLE that implements SEC MUST implement suite 0x01.  Frames to and
from peers that do not use SEC are unchanged.

Protection costs time on every frame: on the microcontrollers this
protocol targets, it adds a little under 100 microseconds per protected
frame, sender and receiver together ({{sec-notes}}).  This is
why SEC is not used by default: the default favours latency, and an
upper layer that needs protection enables it.

For a protected frame, SEC provides:

* confidentiality of the optional fields and the body;
* integrity and authentication of the ta-link header (all of it but
  the RT flag), the SEC field, the optional fields, and the body;
* binding to the two TLEs: keys are derived per session and
  direction from both link addresses ({{sec-handshake}});
* replay protection within a session, and between sessions, because
  each session has new keys.

SEC does not protect the lower-layer header (over 802.11, the MAC
header; the addresses are visible), the size and timing of frames, group addressed frames, or
the SEC Init and SEC Resp messages.

## Suites {#sec-suites}

| Suite | Algorithm | Tag | Status |
|---|---|---|---|
| 0x01 | Ascon-AEAD128 {{SP800-232}} | 64 bits (8 octets) | Mandatory to implement with SEC |
| 0x02 | Ascon-AEAD128 {{SP800-232}} | 128 bits (16 octets) | Optional |
{: title="SEC Suites"}

Other values are reserved.  The tag is the leftmost octets of the
128-bit Ascon-AEAD128 tag, as {{SP800-232}} allows (Section 4.2.1),
and its length is fixed for the life of a session, as Section 4.4
of {{SP800-232}} requires.  Both suites use Ascon-CXOF128 {{SP800-232}} to derive
session keys.

Suite 0x01 is chosen as the default because {{SP800-232}} allows
64-bit tags without special risk analysis, and it is 8 octets (about
11 microseconds at 6 Mbit/s) shorter than suite 0x02.  Shorter tags
are not offered: below 64 bits, {{SP800-232}} limits a key to a
single verification failure, so one forged frame would end a session.

## Long-Term Keys {#sec-keys}

For each peer that uses SEC, the upper layer gives the TLE a long-term
key K (16 octets), a Key ID (1 octet), and a suite.  How the two TLEs
come to share K is out of scope; for example, the upper layer may
agree on it by a key exchange at pairing time, or a user may enter
it.  K MUST be generated with at least 128 bits of entropy
{{RFC4086}}, or by a key agreement of at least that strength.

K SHOULD be pairwise, that is, known only to the two TLEs.  If the
same K is given to more than two devices, any of them can impersonate
any other to the rest, because the link addresses that bind a session
to two TLEs are not secret.

The Key ID lets the upper layer replace K: the responder of a
handshake selects K by the sender's address and the Key ID.  The TLE
does not store K in non-volatile memory; keeping it is the upper
layer's task.

## Policy {#sec-policy}

For each peer, the upper layer sets protection to "off" (the default)
or "required".  When it is required:

* the TLE sets up a session with the peer ({{sec-handshake}}), and
  protects every individually addressed DATA, ACK, and CTRL frame to
  the peer, except SEC Init and SEC Resp;
* a DATA.request for the peer is refused ("no session") while no
  session is in effect; SEC_ESTABLISHED tells the upper layer when it
  can send;
* frames from the peer without SEC are discarded, except group
  addressed DATA (delivered, marked as not protected) and SEC Init and
  SEC Resp ({{rx}}, check 9);
* Busy and Channel move are sent to the peer individually addressed
  and protected ({{busy}}, {{chmove}}).

Both TLEs have to require protection with the same K, Key ID, and
suite; otherwise the handshake fails and SEC_FAILED is signalled.

## Frame Format {#sec-format}

~~~ ascii-art
+--------+----+----+---------+-----+-----------------+------+-----+
| MAC    |Cat.| OI | ta-link | SEC | optional, body  | tag  | FCS |
| hdr 24 | 1  | 3  |  hdr 7  |  3  |   (encrypted)   | 8/16 |  4  |
+--------+----+----+---------+-----+-----------------+------+-----+
~~~
{: title="Protected Frame Layout (lengths in octets)"}

SEC field:
: Session ID (1 octet), then Counter High (2 octets, little-endian).

Session ID:
: Chosen by the responder of the handshake; never 0, and different
  from the Session ID of the session it replaces.

Counter:
: A 32-bit value whose low 16 bits are the Sequence field of the
  header and whose high 16 bits are Counter High.  For DATA and CTRL
  frames, it is the sender's sequence number extended to 32 bits: the
  sender keeps a 32-bit counter and puts its low 16 bits in the
  Sequence field, so the rules for Sequence in {{header}} still hold.
  For ACK frames, it is a separate ACK counter, kept per session,
  that starts at 0 when the session takes effect and increases by one
  for each ACK frame.

The frame is protected with Ascon-AEAD128 as follows:

* Key: the key of the sending direction ({{sec-handshake}}).
* Nonce (16 octets): the ta-link header and the SEC field as sent
  (10 octets), with the RT bit cleared, followed by 6 zero octets.
* Associated data: empty.
* Plaintext: the optional fields and the body.  The ciphertext, which
  has the same length, takes their place, and the tag follows it.

Because the header is part of the nonce, it is authenticated without
associated data, which saves one permutation call per frame.  RT is
excluded so that a retransmission can be sent without protecting it
again.

Nonces never repeat under one key: each direction of a session has its
own key; within a session, the DATA and CTRL counter and the ACK
counter each never repeat; and the Type field, which is part of the
nonce, separates the two counters.  Counters are
compared as signed 32-bit differences ({{dup}}), so a sender MUST start
a new session before its DATA and CTRL counter has advanced by 2^31
since the session took effect, or before its ACK counter reaches 2^31,
and MUST NOT send with the session after that.  The DATA and CTRL
counter also advances with frames sent to other destinations.

A retransmission of a DATA frame and a repetition of a CTRL frame use
the same counter and MUST be identical to the first transmission
except for RT.  A sender MUST NOT protect different content with the
same key and counter.  Protecting the same content again gives the same
octets, so an implementation may either keep the protected frame or
protect it again.

## Receiving {#sec-rx}

For a frame with SEC set, the receiver:

1. Finds the session with the sender (Address 2) whose Session ID
   equals the frame's: the current session, a pending session
   ({{sec-handshake}}), or the previous session, which is kept for
   receiving for PREV_HOLD after a new session takes effect.  If there is none, it discards the frame and
   counts it; if the peer requires protection and no handshake with
   it is in progress, it starts one (this recovers from a restart of
   the receiver).
2. Rebuilds the nonce, verifies the tag, and decrypts with the key of
   the receiving direction.  If verification fails, it discards the
   frame, counts an authentication failure for that key, and does
   nothing else; in particular it sends no T-ACK.  The tag comparison
   SHOULD take constant time.
3. Checks for replay: DATA and CTRL frames go through the duplicate
   record with the 32-bit counter ({{dup}}).  An ACK frame is
   discarded unless its counter is greater than that of every ACK
   frame accepted in the same session.
4. If the session is pending, makes it the current session.
5. Continues as in {{rx}} with the decrypted content.  An immediate
   T-ACK is sent as soon as the frame is verified; it is itself
   protected.

When the authentication failures for one receiving key reach the limit
of {{SP800-232}} (Section 4.4; 2^32 for suite 0x01), the TLE
stops using the session and starts a new one.

## Handshake {#sec-handshake}

A session is set up by three CTRL messages: SEC Init from the
initiator, SEC Resp from the responder, and SEC Fin from the
initiator.  Init and Resp are individually addressed and not
protected; Fin is protected with the new session.  No public-key
operations are used; the cost is one Ascon-CXOF128 computation on
each side.

Keys are derived as:

~~~
K_IR || K_RI || C = Ascon-CXOF128(X, L = 384, Z = "ta-link session")
X = K || Suite || Key ID || Session ID || Network ID (2, LE)
      || MAC_I (6) || MAC_R (6) || R_I (16) || R_R (16)
~~~

where Z is the customization string (15 ASCII octets), MAC_I and
MAC_R are the link addresses of the initiator and the responder in
transmission order, R_I and R_R are the random values of SEC Init and
SEC Resp, K_IR (16 octets) protects frames from the initiator to the
responder, K_RI (16 octets) protects frames in the other direction,
and C (16 octets) is the confirmation sent in SEC Resp.

Initiator:

1. Chooses a new random R_I and sends SEC Init (suite, Key ID, R_I).
   If no valid SEC Resp arrives within HS_WAIT, it sends the same
   SEC Init again (same sequence number and R_I), up to HS_TRIES
   transmissions in total; then it signals SEC_FAILED and stops.
2. On a SEC Resp with the same suite and Key ID, derives the keys and
   compares C with the confirmation received.  If they differ, it
   ignores the SEC Resp and counts it.
3. If they match, the new session takes effect for sending.  The
   previous session, if any, is kept for receiving only, for
   PREV_HOLD, with its own duplicate record.  The TLE sets the
   duplicate record for the peer to not valid,
   sends SEC Fin FIN_REP times (same sequence number) unless a frame
   of the new session arrives from the responder first, and signals
   SEC_ESTABLISHED.

Responder:

1. On a SEC Init with an unsupported suite, or from a sender for which
   it has no long-term key with that Key ID, it sends nothing and
   counts the event.
2. On a SEC Init with the same R_I as its pending session, it sends
   the same SEC Resp again.
3. Otherwise it chooses a new random R_R and a Session ID (not zero,
   and different from those of its current and previous sessions), derives the
   keys, keeps them as the pending session (replacing any earlier
   pending session), and sends SEC Resp (suite, Key ID, Session ID,
   R_R, C).  Its current session, if any, stays in use.
4. When a frame protected with the pending session is verified (SEC
   Fin or any other frame), the pending session becomes the current
   session, the session that was current is kept for receiving only,
   for PREV_HOLD, with its own duplicate record, the duplicate record
   for the peer is set to not valid, and SEC_ESTABLISHED is signalled.  A
   pending session that has not taken effect within HS_PENDING is
   discarded.

The previous session is kept because frames sent before the change
are retransmitted unchanged ({{sec-format}}): without it, a
retransmission that arrives after the change could not be verified,
and the frame would be lost.

Anyone can send a SEC Init, so a SEC Init MUST NOT change any state
other than the pending session.  For SEC Init and SEC Resp from a peer
that requires protection, the receiver does not process the Epoch
field or duplicate detection; restarts are detected from protected
frames.

If a TLE that is waiting for a SEC Resp receives a SEC Init from the
same peer, the TLE whose link address is lower (as a 48-bit number in
transmission order) remains the initiator and ignores the other SEC
Init; the other abandons its own SEC Init and responds.

A TLE starts a handshake when protection is set to required for a
peer and no session is in effect, when it receives a protected frame
from that peer for which it has no session ({{sec-rx}}), before its
counter is exhausted or the failure limit is reached, and when the
upper layer requests it.  It does not start another handshake with
the same peer within HS_WAIT of the previous one.

Session state MUST NOT be stored in non-volatile memory.  After a
start, a TLE has no session, and sessions are set up again.  Because
every session has new keys, frames recorded in an earlier session are
not accepted, and counters and nonces from before a restart cannot
collide with new ones.

## Implementation Notes {#sec-notes}

This section is not normative.

* The nonce of the next frame to a peer is usually known in advance
  (the next counter value, and usually the same header).  The
  initialization of Ascon-AEAD128, which depends only on the key and
  the nonce, can therefore be computed while the processor is idle,
  leaving only the processing of the data and the finalization at
  the time of sending or receiving.
* On processors that run code from external flash memory through a
  cache, placing the Ascon permutation and the frame processing in
  internal memory avoids cache misses, which were measured to cost
  more than the cryptography itself.
* With both measures, on an ESP32-C6 (160 MHz), protecting 15 octets
  took about 18 microseconds and verifying them about 19
  microseconds; the one-way latency of a 16-octet DATA frame increased
  from 314 to 403 microseconds.  Measurements with an upper layer are
  in {{impl-status}}.

# Abstract Service Interface

The service is described by abstract primitives.  How they are
realised (calls, callbacks, queues) is implementation-specific.

DATA.request:
: destination, data, acknowledgement (yes/no), retry limit, lifetime,
  tag, timestamp (yes/no).  Returns accepted, or refused (invalid
  argument, too long, full, lower layer refused, no session).

DATA.confirm:
: tag, result ({{results}}), attempts, request time, result time.
  Issued exactly once per accepted request.

DATA.indication:
: source, group addressed (yes/no), data, sequence number, RSSI,
  receive time, timestamp (if present), protected (yes/no).

EVENT.indication:
: event, peer (if any), value.  Events: CH_MOVE_ANNOUNCED, CH_CHANGED,
  STALL_SUSPECTED (the lower layer has not completed a transmission
  for a configured time), TX_REFUSED, CLOCK_BACK, PEER_UNRESPONSIVE,
  PEER_RESPONSIVE, PEER_RESTARTED, PEER_BUSY, SEC_ESTABLISHED,
  SEC_FAILED.

Control:
: START, STOP (releases the radio), PEER add/remove with per-peer
  options (including protection, suite, Key ID, and long-term key),
  CHANNEL set/move/survey, BUSY announce, SEC new session.

Information:
: LIMITS (maximum data length, with and without protection, W,
  maximum peers), STATS (entity and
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
time of PEER_UNRESPONSIVE; the number of restarts detected; and, with
SEC, handshakes started, completed, and failed, authentication
failures, protected frames discarded for lack of a session, and frames
discarded because they were not protected.  It
SHOULD also keep, for the entity, the number of frames discarded
because of a different wire version, and the number of sends ended by
the window rule of {{dup}}.
Retransmission hides degradation (the delivery ratio stays at 100%
while the first-attempt ratio falls); these counters make it visible.

A TLE SHOULD keep the most recent events (time, event, peer, value) in
a fixed-size ring, so that the upper layer can read the state of
devices without a wired console.

# Protocol Constants {#constants}

| Name | Value |
|---|---|
| Wire version (Version field) | 0x01 |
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
| SEC suite, mandatory to implement | 0x01 (Ascon-AEAD128, 8-octet tag) |
| SEC field | 3 octets |
| HS_WAIT | 10 ms |
| HS_TRIES | 4 |
| FIN_REP | 2 |
| HS_PENDING | 1 s |
| PREV_HOLD | 1 s |
| Key derivation customization string | "ta-link session" |
| Transmit refusal time default | 1 s |
{: title="Constants and Defaults"}

The OI applies to 802.11.  The defaults of T_ack, ACK_DELAY, E2E_WAIT,
and T_BACKSTOP, and the maximum data length, are chosen for 802.11 at
6 Mbit/s or faster; a specification for another lower layer may
define other values.

# Implementation Status {#impl-status}
{:removeInRFC="true"}

This section records the status of known implementations of the
protocol defined by this specification at the time of posting, as
described in {{RFC7942}}.

Reference implementation:
: Available at
  <eref target="https://github.com/tadfmac/ta-link" brackets="angle"/>
  under the Apache License 2.0.  Version 0.1.1 implements this
  specification version; release 0.1.0 implements 0.1.6, whose frame
  format is different.  The measurements in this section were made with
  the earlier frame format, unless stated otherwise.  With the frame
  format of this version, frames were exchanged between two ESP32-C6
  and between an ESP32-C6 and Linux (MT7612U), in both directions, with
  and without SEC (2026-12-24).  The implementation consists of a C99 core with no operating system dependency, with two hardware
  abstraction layers.  The ESP32 layer supports ESP32-C6 and ESP32-S3
  (ESP-IDF 5.5.4; Arduino esp32 core 3.3.8); it uses non-public Wi-Fi
  driver functions for reception and is therefore pinned to that
  ESP-IDF version and those chips; this does not affect the protocol.
  The Linux layer uses a USB Wi-Fi adapter in monitor mode with frame
  injection (mac80211).

Linux:
: Tested on a Raspberry Pi 4 (Linux 6.12) with the Wi-Fi adapters in
  {{tab-linux}}.  These are the only adapters tried; others may also
  be usable.  An adapter is usable if its hardware returns the
  link-layer acknowledgement required by {{lower-80211}} to frames
  addressed to it while ta-link frames are injected in monitor mode;
  some adapters needed the interface in another mode for this.  None
  of the tested adapters reports the transmit status, so only the
  immediate mode is used.  With MT7612U, a client of {{MIMUZ-LINK}}
  on Linux connected to an unchanged ESP32-S3 bridge with an
  application-level ping round trip of 0.98 ms (median), against
  0.80 ms for an ESP32-C6 client, and a bridge on Linux served three
  ESP32-C6 clients.

| Chip (driver) | Acknowledgement obtained with | Result |
|---|---|---|
| MT7612U, USB (mt76x2u) | monitor mode | usable; ping round trip 0.98 ms |
| MT7610U, USB (mt76x0u) | monitor mode | usable; 1.35 to 1.40 ms |
| MT7921AU, USB (mt7921u) | AP mode and a monitor interface | usable; 1.50 ms; the AP sends beacons |
| RTL8812AU, USB (rtw88, built separately for Linux 6.12) | IBSS mode and a monitor interface | usable; 1.61 ms; the PHY rate could not be set |
| RTL8188CUS, USB (rtl8192cu) | IBSS mode and a monitor interface | not usable: reception delayed by about 11 ms; group addressed frames not received |
| BCM43455, built in (brcmfmac) | - | not usable: frames cannot be injected |
{: #tab-linux title="Wi-Fi Adapters Tried on Linux (ping round trip: median, mimuz-link client to an ESP32-S3 bridge)"}

Findings on Linux:
: The MT7612U answers more slowly than an ESP32, so T_ack was set to
  2 ms; its own link-layer
  retries to a peer with a weak signal filled the driver queue and
  delayed every frame by about 1 s, so the Linux layer requests no
  link-layer acknowledgement for its own frames by default and relies
  on the transport's retransmissions; and changing the channel took
  0.9 to 1.8 s.

SEC:
: Implemented in the core (both suites, the handshake, rekeying, and
  replay protection).  Unit tests between two instances reproduce the
  protected frames of {{examples}} octet for octet.  Between Linux
  (MT7612U) and an ESP32-C6 (2026-12-23, ch 13, 6 Mbit/s), in two
  alternating rounds of 1,000 echo exchanges per direction and
  configuration, every reply arrived and no authentication failure
  occurred; with SEC (suite 0x01), the median application round trip
  rose by 0.12 to 0.16 ms (1.30 to 1.42 ms from Linux, 1.31 to 1.33
  against 1.45 to 1.49 ms from the ESP32).  Suite 0x02, a wrong key
  (the handshake fails and nothing is sent), and three rekeyings
  during traffic were also tested.  The rekeying test showed that
  retransmissions of frames sent before a rekeying were lost; the
  previous session is now kept for PREV_HOLD ({{sec-handshake}}).  An
  earlier prototype with a fixed key and no handshake, inside the
  ESP32 adaptation of {{MIMUZ-LINK}}, raised the median radio round
  trip between an ESP32-S3 and an ESP32-C6 from 810 to 970
  microseconds (ESP-NOW with hardware CCMP: 810 to 830); protecting a
  frame took 19.5 microseconds and verifying it 20.0 microseconds on
  the ESP32-S3.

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
: The reference implementation sends and accepts Version 0x01 only,
  implements SEC with suites 0x01 and 0x02, applies the reception
  checks of {{rx}}, and always uses the 0.1.4 addressing (Address 1 =
  destination; Address 3 = sender or broadcast).

Maturity:
: Experimental.  One implementation of the core on two platforms; the
  tests between them cover different chips, drivers, and processors,
  but not independently written code.

# Security Considerations {#security}

Frames without SEC have no authentication, integrity protection, or
confidentiality.  Any station in radio range can read them and can
transmit frames that receivers accept.  In particular:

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

SEC ({{sec}}) prevents these attacks for the individually addressed
frames between two TLEs that require it: their data cannot be read,
and forged, modified, or replayed frames, including T-ACKs, Busy,
Channel move, and epoch changes, are discarded.  The following remain:

* Unprotected frames: group addressed frames (including discovery with
  Network ID 0xFFFF), SEC Init, and SEC Resp are not protected.
  Group addressed DATA from a peer that requires protection is
  delivered marked as not protected, and the upper layer MUST NOT
  treat it as coming from that peer.
* Link-layer acknowledgements: the 802.11 Ack is not authenticated.
  With early result ({{la-result}}), a forged or misdirected L-ACK
  makes the sender report DELIVERED before the protected T-ACK; the
  send is still completed by the T-ACK or counted as a late loss.  An
  upper layer that needs authenticated delivery results disables
  early result.
* Denial of service: jamming and congestion of the shared 2.4 GHz band
  cannot be prevented by any protocol at this layer.  Forged protected
  frames cost the receiver one verification each and count towards
  the failure limit of the key.  Forged SEC Init messages cost the
  responder one key derivation each and can replace a pending
  session, delaying a handshake in progress, but they do not affect
  the current session.  Implementations MAY limit the rate at which
  they answer SEC Init.
* Traffic analysis: addresses, Network ID, frame sizes and timing, and
  the Key ID in SEC Init and SEC Resp remain visible.
* Long-term keys: the protection is no better than the handling of the
  long-term key by the upper layer.  A key shared by more than two
  devices lets any of them impersonate the others ({{sec-keys}}).
  Session keys are derived from the long-term key and values sent in
  the clear, so a disclosed long-term key exposes all recorded
  sessions (there is no forward secrecy).  An upper layer that needs
  forward secrecy replaces the long-term key by a new key agreement.
* Random numbers: nonces are unique because every session has new
  keys, which depend on the random values of both TLEs.  A TLE with a
  weak random number generator weakens this guarantee; requirement 8
  of {{lower}} applies.
* Tag length: with suite 0x01, a forged frame is accepted with
  probability 2^-64 per attempt, and a key is retired after 2^32
  authentication failures ({{sec-rx}}).

Protection is optional, and off by default, so that ta-link can
achieve the lowest latency on constrained devices such as
microcontrollers.  On such hardware, encrypting and authenticating
every frame in software adds octets and processing time to every
frame, which directly increases the round-trip time.  An upper layer
chooses per peer which matters more.

Applicability: ta-link MUST NOT be used, with or without SEC, where
loss or delay of data can cause harm to people or property, for
example safety-related control, because no protocol at this layer can
guarantee delivery on a shared band.  Without SEC, ta-link MUST NOT
carry data whose disclosure or forgery can cause harm, for example
access control, payment, or personal data; an upper layer that does
not use SEC and needs protection has to provide it end to end itself.

# Privacy Considerations {#privacy}

This section follows the guidance of {{RFC6973}}.  ta-link is not
designed to resist fingerprinting.  What an observer in radio range
learns:

* The MAC addresses of the sender and the receiver.  Any 802.11 frame
  exposes them, with or without SEC; how they are chosen does not
  prevent an observer present during use from seeing them.
* The Network ID and the wire version, which reveal that ta-link, and
  possibly which upper layer, is in use.
* The timing, size, and volume of traffic, which can reveal when a
  device is in use (for example, when an instrument is being played).
* With SEC, the Key ID in SEC Init and SEC Resp, which links sessions
  of the same pair of devices.

Upper layers may send identifiers that mean something to people, such
as a device name, a model name, or a label chosen by the user.  These
identify a device, and possibly its owner, far more directly than a
MAC address, and allow it to be recognized across sessions and places.
For example, {{MIMUZ-LINK}} sends a user-assigned label, a device
name, and a model name after each connection.  Without SEC, such
identifiers are visible to anyone nearby.  With SEC they are hidden
when they are sent in protected frames, but not when they are sent in
group addressed frames, for example for discovery.

Beyond SEC, ta-link does not attempt to prevent recognition by
technical means.  It is intended for use under the following
operating assumptions, which upper-layer specifications and products
SHOULD state to users:

* Devices, including the device that others connect to (for example
  a bridge), are powered on only while they are in use.  A device
  that is powered on keeps transmitting (acknowledgements, keep-alive
  messages, and replies) even when no application data flows, so
  leaving it on allows an observer to detect and track it outside its
  period of use.
* Only trusted devices are paired or registered.
* Names and labels sent without protection do not contain personal
  information, unless the user accepts that anyone nearby can read
  them.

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

# Example Frames {#examples}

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
01 01 41 4C 4D 34 12     Version, DATA, AR|HA, Net, Seq
5A                       Epoch
90 3C 64                 Data
~~~

Deferred ACK for two DATA frames (Address 1 = 02:00:00:00:00:01,
Address 2 = Address 3 = 02:00:00:00:00:02):

~~~
7F 32 22 E5
01 02 00 4C 4D 34 12     Version, ACK, no flags, Net, 0x1234
35 12                    0x1235
~~~

Group addressed Busy of 14 ms (Address 1 = Address 3 = broadcast):

~~~
7F 32 22 E5
01 03 00 4C 4D 36 12     Version, CTRL, no flags, Net, Seq 0x1236
5A 02 0E 00              Epoch, Busy, 14 ms
~~~

Protected DATA frame, the same as the first example but with SEC:
suite 0x01, Session ID 0x01, Counter High 0x0001 (counter 0x00011234),
and the key of the sending direction 00 01 02 ... 0F.  The nonce is
01 01 51 4C 4D 34 12 01 01 00 00 00 00 00 00 00, and the plaintext is
the Epoch and the data (5A 90 3C 64):

~~~
7F 32 22 E5
01 01 51 4C 4D 34 12     Version, DATA, AR|SEC|HA, Net, Seq
01 01 00                 Session ID, Counter High
5D CB D1 FB              Epoch and data, encrypted
D5 CA D6 3B D0 9D 54 C3  Tag (leftmost 8 octets)
~~~

Protected immediate ACK of that frame in the other direction, with
the key 10 11 12 ... 1F, ACK counter 0 (nonce
01 02 10 4C 4D 00 00 01 00 00 00 00 00 00 00 00):

~~~
7F 32 22 E5
01 02 10 4C 4D 00 00     Version, ACK, SEC, Net, ACK counter
01 00 00                 Session ID, Counter High
06 FD                    0x1234, encrypted
5F 1C 97 06 F6 90 52 57  Tag
~~~

These values were computed with an implementation of Ascon-AEAD128
that matches the known-answer tests of {{SP800-232}}.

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
| SEC optional, off by default, chosen per peer (new in 0.1.5) | Shortest frames and lowest latency when not needed; protection where needed without changing the upper layer's data | With SEC, about +160 microseconds per radio round trip measured on ESP32 (two protections and two verifications); 11 octets per frame |
| Ascon-AEAD128 in software (new in 0.1.5) | Works on any processor; designed for constrained devices; standardized in {{SP800-232}} | Slower than hardware CCMP where a chip has it (+20 microseconds for ESP-NOW with CCMP) |
| 64-bit tag (new in 0.1.5) | 8 octets shorter than a full tag | Forgery probability 2^-64 per attempt; key retired after 2^32 failures |
| Header bound through the nonce, no associated data (new in 0.1.5) | One permutation call less per frame; initialization can be computed in advance | Retransmissions must be identical except RT |
| Session keys from a handshake (new in 0.1.5) | No non-volatile state; no nonce reuse after restarts; no replay across sessions; no public-key operations | One handshake (about 1 round trip) after each start before protected data can be sent |
| T-ACKs protected under SEC (new in 0.1.5) | Loss cannot be hidden by forged T-ACKs | In immediate mode the sender learns the result about 50 microseconds later (measured); in link-assisted mode with early result no change |
| Group addressed frames not protected | No group keys to manage | Busy and Channel move are sent per peer to peers using SEC |
| No ordering | A retry does not delay later data | The upper layer reorders if needed |
| W per peer, R reserved slots | Fixed memory; unresponsive peers do not block others | "Full" refusals when many peers are slow |
| 7-octet header, no Magic field (new in 0.1.8) | T-ACK for one DATA 4 octets shorter without SEC (84 to 76 microseconds at 6 Mbit/s); DATA 1 octet shorter | The lower layer has to identify ta-link frames and report exact lengths. Not interoperable with 0.1.7 and earlier |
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
* AES-CCM (as in 802.11 CCMP) as the mandatory suite: fast only where
  the chip provides AES hardware that the transport can use per frame;
  in software on small processors, Ascon-AEAD128 needs fewer
  operations.  It can be added as another suite (Open Issues).
* Using the long-term key directly with a counter stored in
  non-volatile memory: wears the memory, and a lost update reuses
  nonces.
* A random value per start in every frame instead of a handshake:
  more octets per frame, and frames from an earlier session can be
  replayed.
* 32-bit tags: {{SP800-232}} then allows a single verification
  failure per key, so one forged frame would end a session.
* Protecting group addressed frames with a group key: key
  distribution for groups is policy, and most traffic in the target
  use is individually addressed.

# Open Issues

1. The Organization Identifier: a locally administered value is not
   sanctioned by {{IEEE802c}} as an OI.  It is to be
   replaced by a Company ID from the IEEE Registration Authority.
   Until then the value is for experiments only.
2. Power saving (wake windows) and retries to sleeping peers.
3. Per-peer PHY rate.
4. An independently written implementation and interoperability
   tests between independent implementations.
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
12. SEC: the keyed use of Ascon-CXOF128 for key derivation is not
    itself specified by {{SP800-232}} and needs review.  Test vectors
    for the handshake.  An AES-CCM suite for chips with AES hardware.
    Protection of group addressed frames.  Interaction with link-layer
    retransmissions and the precomputation of nonces when flags vary.
13. Other lower layers: only 802.11 is defined.  Link addresses are
    kept at 48 bits so that a device attached to two lower layers
    could relay frames between them; a lower layer whose stations have
    only 64-bit addresses needs a mapping.  Whether such relaying
    belongs in ta-link or in the upper layer is open.  A SEC Resp is
    44 octets from the ta-link header on, so a lower layer with shorter
    frames would need fragmentation for the handshake, or could not
    use SEC.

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

0.1.5 (2026-12-23):
: Optional authenticated encryption (SEC) of individually addressed
  frames with Ascon-AEAD128: suites, frame format, nonce, session
  handshake and key derivation, reception rules, per-peer policy,
  protected T-ACKs, and replay protection with a 32-bit counter.  The
  SEC flag and CTRL subtypes 0x03 to 0x05 are defined; the wire
  version is unchanged, because receivers of 0.1.4 discard frames with
  SEC set and ignore unknown CTRL subtypes.  Security Considerations
  rewritten; Privacy Considerations added.

0.1.6 (2026-12-23):
: Editorial: ta-link is described as a transport for short-range
  radio links, defined in this document over IEEE 802.11.  The title
  and abstract changed; the parts that depend on 802.11 are listed
  ({{scope}}); the requirements on the lower layer are split into
  general ones and those for 802.11 ({{lower-80211}}); the term link
  address is defined.  The motivation no longer states a latency
  bound, and IEEE 802.15.4 is described as a possible lower layer.
  Open issue 4 updated and 13 added.  Frames and
  procedures are unchanged; the wire version is unchanged.

0.1.7 (2026-12-24):
: Editorial: the location, release, and license of the reference
  implementation added to {{impl-status}}.  Frames and procedures are
  unchanged; the wire version is unchanged.

0.1.8 (2026-12-24):
: New frame format, not interoperable with 0.1.7 and earlier.  The
  ta-link header is 7 octets instead of 8: the Magic field (0x7A) is
  removed, because the lower layer identifies ta-link frames.  The EP
  flag (0x20) is removed and reserved; the Epoch field is always
  present in DATA and CTRL frames, as before.  ACK frames no longer
  have a Count octet, and an ACK frame without SEC carries the first
  acknowledged sequence number in the Sequence field, which was 0.  The
  SEC nonce changes with the header (10 octets and 6 zero octets).  The
  wire version is numbered again from 1 (0x01); earlier versions of
  this document used the values 0x01 to 0x04 with the previous formats
  and reserved some values, and those reservations are removed.  The
  lower layer is required to report the exact frame length.  A session
  is replaced before its counter has advanced by 2^31 instead of 2^32,
  because counters are compared as signed values.  The example frames
  are updated.

# Acknowledgments
{:numbered="false"}

ESP-NOW {{ESPNOW}} showed that a connectionless low-latency transport
directly over 802.11 is valuable for musical instruments, and ta-link
builds on that experience; the wish to offer such a transport under
open terms, unlike licensed technologies such as Bluetooth, is the
origin of this work.

This protocol was designed and implemented with the help of an AI
coding assistant.
