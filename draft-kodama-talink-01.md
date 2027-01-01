---
title: "ta-link: A Low-Latency Connectionless Transport for Short-Range Radio Links"
abbrev: "ta-link"
category: exp
docname: draft-kodama-talink-01
submissiontype: IETF
ipr: trust200902
v: 3
date: 2027-01-01
venue:
  github: "tadfmac/ta-link-spec-draft"
  latest: "https://tadfmac.github.io/ta-link-spec-draft/"
keyword:
  - 802.11
  - 802.15.4
  - GMSK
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
  IEEE802.15.4:
    title: "IEEE Standard for Low-Rate Wireless Networks"
    author:
      org: IEEE
    date: 2024
    seriesinfo:
      IEEE Std: 802.15.4-2024

informative:

  RFC768:
  RFC791:
  RFC1982:
  RFC3758:
  RFC4944:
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
over three lower layers: IEEE 802.11, using Action frames of the Vendor
Specific category without association to an access point; IEEE
802.15.4 at 2.4 GHz and 250 kbit/s, using Data frames without a
coordinator; and the same frames at 2 Mbit/s with GMSK.  Other
lower layers may be defined later.  It defines the frame format,
addressing, transport-level acknowledgement and retransmission with a
per-send retry limit and lifetime, duplicate detection across sender
restarts, channel move and receiver busy announcements, and an
abstract service interface.  It defines no encryption or
authentication.  The protocol does not depend on any particular chip, driver, or operating system; what it needs from the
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
802.11.  This document defines it over IEEE 802.11, over
IEEE 802.15.4, and, with the frames of IEEE 802.15.4, at 2 Mbit/s.  It identifies the parts that depend on the lower layer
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
  ta-link can use it as a lower layer ({{over-154}} and {{over-2m}}).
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
   ta-link fields that replace them are 13 octets (Category, OI,
   Protocol Number, header, and Epoch), a saving of about 31
   microseconds per frame,
   which is small compared with the preamble and channel access.

ta-link therefore sits directly on the link layer (in this document,
the MAC of 802.11 or 802.15.4) and provides only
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
  frames.  In this document, the MAC and PHY of IEEE 802.11
  {{IEEE802.11}} or of IEEE 802.15.4 {{IEEE802.15.4}}.

Link address:
: A 48-bit address that identifies a station on the lower layer.  Over
  802.11, it is the MAC address; for 802.15.4, see {{addr-154}}.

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
  for an individually addressed frame; over 802.11 and 802.15.4, the
  Ack frame.

Transport acknowledgement (T-ACK):
: A ta-link ACK frame ({{ack-body}}) or a piggybacked acknowledgement
  ({{piggyback}}).

Attempt:
: One transmission of a DATA frame by the TLE.  Retransmissions done
  by the lower layer within one attempt are not counted.

Acknowledged send:
: A send of an individually addressed DATA frame with the AR flag set.

Outstanding send:
: An acknowledged send that is not complete: no T-ACK for it has arrived, and it has not ended without
  one.  With early result ({{la-result}}), its result can already have been reported.

Sender epoch:
: A one-octet value chosen at random by a TLE each time it starts.

Network ID:
: A 16-bit value that separates independent ta-link networks on the
  same channel.

Lifetime:
: The time, counted from the request to send, after which an
  acknowledged send is not attempted again.

## Versions {#versions}

Three numbers are used, and they are independent of each other:

Specification version:
: The version of this specification as a document.  This document is
  specification version 0.1.13.  Earlier private drafts called "v0.1"
  to "v0.3" are 0.1.1 to 0.1.3.

Wire version:
: The value carried in the Version field of every frame ({{header}}).
  **This specification defines wire version 1 (0x01).**  Each
  specification version states its wire version explicitly; the wire
  version is not derived from the specification version.  It belongs to
  ta-link alone: another protocol that uses the same Organization
  Identifier has its own Protocol Number ({{oi}}) and its own versions.

Internet-Draft revision:
: The revision number of this Internet-Draft (-00, -01, ...).

A new wire version is assigned only when a change makes frames or
procedures incompatible with the previous wire version.  Changes that
do not affect interoperation (editorial changes, clarifications, and
compatible extensions that use reserved flags or CTRL subtypes, which
receivers already ignore) keep the wire version.  Several
specification versions can therefore share one wire version.

Specification versions 0.1.8 and earlier used other frame formats,
without the Protocol Number; the differences are listed in the Change
Log.  They do not interoperate with this version, and MUST NOT be used
on the same channel with the same OI, because the reception checks
({{rx}}) do not reliably tell their frames apart.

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
| (this document: IEEE 802.11   |  802.11 in Sections 3.1 and 4,
| or IEEE 802.15.4 frames)      |  others in Sections 13 and 14
+-------------------------------+
~~~
{: title="Layering"}

Sections 1 to 12 describe ta-link over 802.11.  In them, only the
following parts depend on 802.11: the requirements of {{lower-80211}}; the MAC header ({{machdr}}) and the
Category, OI, and Protocol Number fields ({{oi}}); the form of reception checks 1 and 6
({{rx}}); channel numbers; the defaults in {{constants}} that depend
on the PHY rate (T_ack and the values derived from it) and the
maximum data length; and the example frames ({{examples}}).  The
ta-link header and everything that follows it in a frame, and the
procedures for acknowledgement, retransmission, duplicate detection,
timing, channel moves, and busy announcements, do not depend on
802.11.  {{over-154}} gives the corresponding parts for 802.15.4, and
{{over-2m}} those for 2 Mbit/s.

A specification of ta-link over a further lower layer would state: how
ta-link frames are carried and distinguished from other traffic,
including where the Protocol Number ({{oi}}) is placed; how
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
* per-peer statistics and an event log.

The upper layer decides: which peers to communicate with; which
channel to use and when to move; which data requests acknowledgement;
retry limits and lifetimes; the maximum number of peers; and what to do when a peer stops responding or
the lower layer refuses transmission.

ta-link does not guarantee in-order delivery.  A retransmitted DATA
frame can arrive after a later one.  An upper layer that needs order
uses the sequence number in the receive indication.

Out of scope: peer discovery and pairing, channel selection policy,
and encryption and authentication ({{security}}).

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
   padding.  The length of the data and the number of sequence
   numbers in an ACK frame are derived from it.
4. Channel: set and report the operating channel.
5. Clock: provide a time in microseconds ({{clock}}).
6. Transmit status (OPTIONAL): report, for each individually addressed
   frame, whether an L-ACK was received.  This is needed for the
   link-assisted acknowledgement mode ({{modes}}).
7. Operation without association: send and receive without
   association or connection setup with any other station.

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
  Category, OI, and Protocol Number of {{oi}}.  The sender is
  Address 2.
* Received Vendor Specific Action frames with the OI and Protocol
  Number of {{oi}} whose Address 1 is the station's own address or the broadcast address are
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
+--------+----------+----+--------+---------+----------+------+-----+
| MAC    | Category | OI | Proto. | ta-link | optional | body | FCS |
| hdr 24 |    1     | 3  | No. 1  | hdr 7   |  0..7    |      |  4  |
+--------+----------+----+--------+---------+----------+------+-----+
~~~
{: title="Frame Layout (lengths in octets)"}

The ta-link header immediately follows the Protocol Number.  There is no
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

The link layer of the sender can change the second octet of Frame Control; for example, it sets
the Retry bit when it retransmits.  A receiver MUST NOT discard a frame for that reason.

## Category, Organization Identifier, and Protocol Number {#oi}

Category is 127 (Vendor Specific).  The Organization Identifier (OI)
is EA:2D:31, a Company ID (CID) assigned by the IEEE Registration
Authority.  Versions of this document before 0.1.11 used the provisional
value 32:22:E5; frames with it are discarded ({{rx}}).

An OI identifies an organization, not a protocol.  The Protocol
Number, an octet placed next to the OI, identifies the protocol among
those that use the same OI.  For ta-link it is 0x01.

* The holder of the OI assigns Protocol Numbers.  A number MUST NOT be
  assigned to more than one protocol.
* The Protocol Number of ta-link does not change with the wire
  version.  Versions are given only by the Version field of the ta-link
  header ({{header}}).
* The format of the octets after the OI and the Protocol Number,
  including how versions are expressed, is defined by each protocol.
* The Protocol Number of ta-link is the same over any lower layer.  The
  specification for a lower layer states where it is placed: over
  802.11, it follows the OI; in 802.15.4 frames ({{over-154}} and
  {{over-2m}}), it precedes the OI ({{frame-154}}).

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
the lower layer does that, by the OI and the Protocol Number
({{oi}}).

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
  ({{rx}}).  A TLE sends such frames while 0xFFFF is its own Network ID.

Sequence:
: Per-sender sequence number.  The sender increments it by one for
  each new DATA or CTRL frame, modulo 2^16, and uses the same value
  for retransmissions and for repetitions of the same CTRL
  announcement.  The number of a DATA frame MUST be assigned when its first attempt is
  made, not earlier: a send can be deferred for a long time ({{busy}}), and with an old number it could
  not be retransmitted ({{dup}}).  The initial value MUST be chosen at random at each
  start.  In an ACK frame, this field is the first acknowledged
  sequence number ({{ack-body}}).

## Flags {#flags}

| Mask | Name | Meaning |
|---|---|---|
| 0x01 | AR | Acknowledgement requested. DATA only, individually addressed only |
| 0x02 | TS | Timestamp field present. DATA only |
| 0x04 | PA | Piggybacked ACK field present. DATA only, individually addressed only |
| 0x08 | RT | DATA: this attempt is a retransmission. ACK: an acknowledged DATA carried RT |
| 0x10 | - | Reserved for a future security extension. MUST be 0 on send; a frame in which it is set MUST be discarded ({{rx}}) |
| 0x20 | - | Reserved, as 0x80 |
| 0x40 | HA | DATA with AR only: link-assisted mode ({{modes}}) |
| 0x80 | - | Reserved. MUST be 0 on send; ignored on receipt |
{: title="Flags"}

Because receivers ignore the reserved flags 0x20 and 0x80, a flag that
adds a field to the frame cannot be introduced with them without a new
wire version.

Flag 0x10 is reserved for a future security extension, for example one that authenticates or encrypts frames.
This document does not define such an extension.  A specification that does sets the flag in the frames that it protects and defines
what follows the header in them.  Receivers that do not know the extension discard these
frames and never take protected content for data.  The flag MUST NOT be used for any other purpose.
It was the SEC flag in specification versions 0.1.5 to 0.1.9.  An extension for another purpose that
changes what follows the header can use a reserved value of the Type field instead; receivers discard such frames as well.

## Optional Fields

The following fields come after the header, in this order.  Epoch is always present in DATA and CTRL
frames.  Timestamp and Piggybacked ACK are present in DATA frames in which their flags
are set:

| Field | Flag | Octets | Content |
|---|---|---|---|
| Timestamp | TS | 4 | Sender clock when the send was requested, microseconds, modulo 2^32 |
| Piggybacked ACK | PA | 2 | Sequence number of one DATA frame from the destination being acknowledged |
| Epoch | - | 1 | Sender epoch ({{dup}}) |
{: title="Optional Fields"}

ACK frames MUST NOT carry any of these fields.  TS and PA MUST be 0 in ACK and CTRL
frames, and receivers discard ACK and CTRL frames in which one of them is set ({{rx}}).

## Bodies

### DATA

Upper-layer data follows the optional fields.  Its length is given by
the frame length.

### ACK {#ack-body}

An ACK frame acknowledges n DATA frames (n is 1 or more).  It is
individually addressed to their sender.

The Sequence field of the header is the first acknowledged sequence
number, and the other n - 1 follow the header, 2 octets each.  An ACK
frame for one DATA frame is therefore the header alone.

n follows from the frame length.  Receivers discard an ACK frame if the
length of the list is not a multiple of 2 octets.  Receivers MUST
accept n up to at least 8.

### CTRL

After the Epoch field: a Subtype octet and its body.

| Subtype | Name | Body |
|---|---|---|
| 0x01 | Channel move | New channel (1 octet), delay until the move in ms (2) |
| 0x02 | Busy | Time in ms during which the sender cannot return acknowledgements (2); 0 means available again |
{: title="CTRL Subtypes"}

Other subtypes are reserved and ignored on receipt.

## Length

The maximum upper-layer data length is 1400 octets over 802.11, and 92
octets in 802.15.4 frames ({{const-154}} and {{const-2m}}).  An implementation
MAY support a smaller maximum and MUST report it through the service
interface.  For compatibility with transports limited to 250 octets,
upper layers SHOULD keep data at 250 octets or less.  An upper layer
that is to work over any lower layer takes the maximum from the service
interface.

# Reception {#rx}

A receiving TLE MUST discard a frame unless all of the following hold,
checked in this order:

1. It is a ta-link frame of the lower layer: over 802.11, a
   Management Action frame with Category 127 and the OI and Protocol
   Number of {{oi}}; for 802.15.4 frames, see {{rx-154}}
   and {{frame-2m}}.
2. Version equals the receiver's wire version.  Frames discarded for
   this reason SHOULD be counted separately ({{mib}}).
3. Type is DATA, ACK, or CTRL, and the reserved flag 0x10 is clear.
4. For ACK and CTRL, TS and PA are clear.
5. Network ID equals the receiver's, or it is 0xFFFF and the frame is
   DATA.
6. The destination (over 802.11, Address 1) is the receiver's link
   address or the broadcast address.
7. The frame is long enough for the header, the optional fields
   indicated by the flags, the Epoch field of DATA and CTRL, and the
   minimum body of its type.  For ACK, the list has a valid length ({{ack-body}}).
   For CTRL, the minimum body is the Subtype octet.  The data of a DATA frame can be empty.

A frame that fails a check has no effect: in particular, no T-ACK is sent for it.

The following are not errors and are handled as stated:

* AR on a group addressed DATA frame, or on a DATA frame with Network
  ID 0xFFFF: no T-ACK is sent.
* HA without AR: HA is ignored.
* The reserved flags 0x20 and 0x80 and reserved CTRL subtypes: ignored.
* A CTRL frame that is too short for the body of its subtype: the
  Epoch field is processed, the rest is ignored.
* PA on a group addressed DATA frame, or on a DATA frame with Network ID 0xFFFF: the field is
  skipped and acknowledges nothing.  The number in it could be for another TLE.
* DATA or CTRL from a sender that is not a configured peer: processed like a frame from a configured peer, as far as
  the receiver keeps state for that sender.  Without that state, there is no duplicate
  detection, DATA with AR set is acknowledged immediately, and repetitions of a CTRL frame can be signalled more than once.

Then, by type:

DATA:
: If AR is set, HA is clear, and the frame is addressed to the
  receiver, send an ACK immediately, even if the frame is a duplicate
  ({{rx-ack}}).  If AR and HA are set and the frame is addressed to
  the receiver, schedule a deferred T-ACK, even if the frame is a
  duplicate.  If PA is set and the frame is addressed to the receiver, process the piggybacked acknowledgement.
  Process the Epoch field ({{dup}}).  Discard the frame if it is a
  duplicate; otherwise deliver it to the upper layer.

ACK:
: If addressed to the receiver, decide the outstanding send to the source of the ACK frame
  that matches, for each sequence number.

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
   plus jitter ({{tack}}), counted from the moment at which the frame is handed to the lower layer.
2. If no T-ACK arrives in time, retransmit with the same sequence
   number and RT set, subject to the window rule of {{dup}}.  By default the interval is T_ack plus jitter
   every time (not increased).  An implementation MAY offer, per
   peer, an increasing interval (for example T_ack, 2*T_ack,
   4*T_ack).
3. Stop when a T-ACK arrives (DELIVERED), when the retry limit is
   reached (NO_ACK), or when the lifetime has passed (EXPIRED).

The sequence diagrams in this document are examples.  Time runs from top to bottom, X marks a frame
that is lost, and a number such as 10 is a sequence number.  {{fig-imm-ok}} shows a send without
losses.  L-ACKs are not shown, because they do not matter in this mode.

~~~
A (sender)                             B (receiver)
|  upper layer sends                   |
|-------- DATA 10, AR ---------------->|
|<------- T-ACK 10 --------------------|  delivers the data
|  result: DELIVERED                   |
|                                      |
~~~
{: #fig-imm-ok title="Immediate Mode without Losses"}

~~~
A (sender)                             B (receiver)
|  upper layer sends                   |
|-------- DATA 10, AR ---------X       |
|                                      |
|  T_ack + jitter has passed           |
|-------- DATA 10, AR, RT ------------>|
|<------- T-ACK 10, RT ----------------|  delivers the data
|  result: DELIVERED, 2 attempts       |
|                                      |
~~~
{: #fig-imm-data title="Immediate Mode, DATA Frame Lost"}

~~~
A (sender)                             B (receiver)
|  upper layer sends                   |
|-------- DATA 10, AR ---------------->|
|        X--- T-ACK 10 ----------------|  delivers the data
|                                      |
|  T_ack + jitter has passed           |
|-------- DATA 10, AR, RT ------------>|
|<------- T-ACK 10, RT ----------------|  duplicate: T-ACK again,
|  result: DELIVERED, 2 attempts       |  but not delivered again
|                                      |
~~~
{: #fig-imm-ack title="Immediate Mode, T-ACK Lost"}

In {{fig-imm-data}} and {{fig-imm-ack}}, A sees the same: no T-ACK.  It therefore does the same in both cases, and B finds
out by the sequence number whether the data is new ({{dup}}).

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

A status that arrives for an earlier attempt, after a later one was made, is ignored.  If the lower layer refuses a further attempt, or the
first attempt of a deferred send ({{busy}}), in either mode, the attempt counts as one for which no T-ACK arrived.  It ends after the time
that a TLE waits when nothing is reported: T_ack plus jitter in immediate mode, T_BACKSTOP in link-assisted mode.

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

{{fig-la-ok}} to {{fig-la-drop}} show this mode with early result.  Without early result, DELIVERED is
reported where the figures say that the send is complete.

~~~
A (sender)                             B (receiver)
|-------- DATA 10, AR, HA ------------>|
|<------- L-ACK -----------------------|  delivers the data;
|  result: DELIVERED (early)           |  ACK_DELAY starts
|                                      |
|-------- DATA 11, AR, HA ------------>|
|<------- L-ACK -----------------------|  delivers the data
|  result: DELIVERED (early)           |
|                                      |  ACK_DELAY has passed
|<------- T-ACK 10 and 11 -------------|
|  both sends are complete             |
|                                      |
~~~
{: #fig-la-ok title="Link-Assisted Mode, Two Sends and One T-ACK"}

~~~
A (sender)                             B (receiver)
|-------- DATA 10, AR, HA -----X       |
|  no L-ACK: next attempt at once      |
|-------- DATA 10, AR, HA, RT -------->|
|<------- L-ACK -----------------------|  delivers the data;
|  result: DELIVERED (early)           |  ACK_DELAY starts
|                                      |
|                                      |  ACK_DELAY has passed
|<------- T-ACK 10, RT ----------------|
|  the send is complete                |
|                                      |
~~~
{: #fig-la-fail title="Link-Assisted Mode, L-ACK Failure"}

~~~
A (sender)                             B (receiver)
|-------- DATA 10, AR, HA ------------>|
|<------- L-ACK -----------------------|  the frame is dropped
|  result: DELIVERED (early)           |  after the L-ACK
|                                      |
|  E2E_WAIT has passed                 |
|-------- DATA 10, AR, HA, RT -------->|
|<------- L-ACK -----------------------|  delivers the data;
|  no second result                    |  ACK_DELAY starts
|                                      |
|                                      |  ACK_DELAY has passed
|<------- T-ACK 10, RT ----------------|
|  the send is complete                |
|                                      |
~~~
{: #fig-la-drop title="Link-Assisted Mode, Frame Dropped after the L-ACK"}

If A never received a T-ACK in {{fig-la-drop}}, it would count a late loss after the last attempt.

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
: The lower layer refused the first attempt, made when the send was requested.  The frame has not been transmitted, so
  the upper layer can resend at once without creating a duplicate.

{{fig-send}} shows how an acknowledged send ends when early result is not used.  Attempts that are
deferred ({{busy}}) and TX_FAIL are not shown.

~~~
 send accepted
      |
      v
 +---------+  T-ACK arrives
 | attempt |------------------------------> DELIVERED
 +---------+
   ^     |
   |     |  no T-ACK in time, or L-ACK failure
   |     v
   |  may another attempt be made?
   |     |     |
   +-yes-+     +-no: retry limit or
                     window rule ---------> NO_ACK

 at any time: the lifetime passes --------> EXPIRED
~~~
{: #fig-send title="Results of an Acknowledged Send"}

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
  acknowledge; a number already in the list is not added again, but the RT flag of the new frame is noted.  The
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

If the lower layer refuses an ACK frame, the TLE does not send it again; the peer recovers by retransmitting.

A further attempt of a DATA frame keeps its PA field, because the earlier attempt may have been lost.

~~~
A                                      B
|-------- DATA 10, AR, HA ------------>|
|<------- L-ACK -----------------------|  delivers the data;
|  result: DELIVERED (early)           |  ACK_DELAY starts
|                                      |
|                                      |  upper layer replies before
|                                      |  ACK_DELAY has passed
|<------- DATA 70, AR, HA, PA = 10 ----|
|-------- L-ACK ---------------------->|  result: DELIVERED (early)
|  the send of 10 is complete;         |
|  delivers the data;                  |
|  ACK_DELAY starts                    |
|                                      |
|  ACK_DELAY has passed                |
|-------- T-ACK 70 ------------------->|  the send of 70 is complete
|                                      |
~~~
{: #fig-piggyback title="A Reply Carries the T-ACK"}

In {{fig-piggyback}}, the reply of B saves one frame.  Had B nothing to send, the T-ACK for 10 would have
followed in an ACK frame when ACK_DELAY had passed.

## Limits on Outstanding Sends {#outstanding}

A TLE MAY have up to W outstanding sends to one peer.  W is
implementation-defined, reported through the service interface, and
SHOULD be at least 4.  With early result, a send counts until it is complete ({{la-result}}), not only until
its result is reported.

If outstanding-send slots are shared among peers, a TLE MUST reserve R
slots (default 2) for peers that have no outstanding send: a peer with
an outstanding send cannot start a new acknowledged send when R or
fewer slots are free.  This keeps unresponsive peers from blocking all
others.

## Unresponsive Peers {#unresponsive}

A TLE MUST count, per peer, consecutive sends that end without a T-ACK, and reset the
count when a T-ACK for an outstanding send arrives.  These are NO_ACK results and late losses ({{la-result}}).  A send that ended because its lifetime passed does not count, also with early result.  When the count reaches a value set by the
upper layer, it signals PEER_UNRESPONSIVE once; when such a T-ACK arrives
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
attempt after the first for a DATA frame once it has assigned 32 or
more newer sequence numbers (to any destination); the send then
ends with NO_ACK.  Since the receiver has seen no number newer than
the sender's latest, every retransmission falls inside the window.
With the default T_ack, a retransmission is due within 2.5 ms, so this
limit matters only for senders that assign more than about 12 numbers
per millisecond.

A TLE chooses its epoch at random at each start and MUST NOT store it
in non-volatile memory.  When a receiver sees a different epoch from a
known sender, it MUST set the duplicate record for that sender to not
valid before processing the frame, and signal PEER_RESTARTED.
A Busy that the sender announced before ({{busy}}) ends as well.

~~~
A                                      B
|-------- DATA 10, epoch 5A ---------->|  A is known, epoch 5A
|<------- T-ACK 10 --------------------|
|                                      |
|  A restarts: new epoch, new          |
|  sequence numbers; sends nothing     |
|  until T_BACKSTOP has passed         |
|  since its last frame                |
|                                      |
|-------- DATA 9, epoch C3 ----------->|  epoch differs: duplicate
|<------- T-ACK 9 ---------------------|  record not valid,
|                                      |  PEER_RESTARTED;
|                                      |  delivers the data
|                                      |
~~~
{: #fig-restart title="A Sender Restarts"}

In {{fig-restart}}, A happens to start again with a number that B has already received before the restart.
B delivers the data all the same, because the epoch differs.  A learns nothing of this; its send succeeds as usual.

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
without restarting the device has to wait, and sends no T-ACKs either during this time.

# Timing {#timing}

The values in this section are those for 802.11.  {{const-154}} gives
those for 802.15.4, and {{const-2m}} those for 2 Mbit/s.


## Clock {#clock}

All timers use one internal microsecond clock, which MUST NOT go
backwards.  If an implementation detects that its time source went
backwards, it MUST treat the step as time during which the clock was
stopped (internal time does not go back), re-arm its timers, and
signal CLOCK_BACK.  To detect this, it MUST read the time periodically
by a means that does not depend on that time source.

## T_ack and Jitter {#tack}

The default T_ack is 2000 microseconds and can be set by the upper
layer.  It has to be longer than the time in which T-ACKs usually
arrive: in the tests of {{impl-status}} this was about 0.8 ms at
6 Mbit/s, and a T_ack of 0.8 ms caused
more than one needless retransmission per exchange of a message and its
reply.  An implementation MAY adapt T_ack per peer from round-trip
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
Samples are taken only from sends with a single attempt, acknowledged without RT.  The
smoothing is that of {{RFC6298}}.

## Receiver Busy {#busy}

T-ACKs are returned by software, so a receiver whose processing is
suspended (for example while writing non-volatile memory) returns
none.  The longest suspension that does not cause NO_ACK in immediate
mode is T_ack * (retry limit + 1), about 8 ms with the defaults.
Upper layers SHOULD perform long suspensions when not communicating.

Before an unavoidable suspension, a TLE MAY send a group addressed
Busy with the duration (by default 2 times in total, same sequence number),
and a Busy with 0 when it ends.  The duration MUST NOT exceed BUSY_MAX
(1000 ms); a longer suspension is announced again before the previous
duration ends.  A receiver MUST treat a larger value as BUSY_MAX.  A TLE MUST process Busy: on a non-zero
duration, it MUST defer attempts to that peer until the duration ends,
a Busy with 0 arrives, or a DATA frame arrives from that peer.
This applies to attempts of acknowledged sends; other DATA frames and ACK frames can be sent.  The DATA frame that ends the
wait can also be a duplicate or group addressed.
Deferred time is not counted as attempts; lifetimes still apply.  A send does not end with NO_ACK, or as a late loss, while the peer
is busy.  If one would have ended so, for any reason, it ends at once when the peer is available again, unless its T-ACK has arrived by then.  The
announcement is signalled as PEER_BUSY.

~~~
A                                      B
|<------- Busy, 50 ms, to all ---------|
|<------- the same again --------------|
|  PEER_BUSY                           |  stops processing
|                                      |
|  upper layer sends to B:             |
|  the attempt is deferred             |
|                                      |
|                                      |  available again
|<------- Busy, 0 ms, to all ----------|
|<------- the same again --------------|
|  PEER_BUSY                           |
|-------- DATA 10, AR ---------------->|
|<------- T-ACK 10 --------------------|  delivers the data
|                                      |
~~~
{: #fig-busy title="A Receiver Is Busy"}

In {{fig-busy}}, the send of A uses no attempt while B is busy.  If both frames with 0 were lost, A would
send when the 50 ms have passed.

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
channel and the delay, a number of times in total chosen by the upper layer (default 3), with
the same sequence number, and moves itself
after the delay.  A receiving TLE signals CH_MOVE_ANNOUNCED.  Whether
to move is decided by the upper layer; by default the receiver moves
after the delay, and the upper layer can disable this.
If another Channel move arrives before the delay has passed, it replaces the earlier one.  A frame with
the same source and sequence number is a repetition, not another Channel move, and does not start the delay again; a receiver SHOULD recognise
it also if the source is not a configured peer.  The copies SHOULD be sent without pauses between them,
because all contain the same delay.  A TLE that cannot use the new channel stays on its channel
and signals no CH_CHANGED.

~~~
A (channel 1)                          B (channel 1)
|---- Move, 11, 100 ms, to all --X    |
|---- the same again ----------------->|  CH_MOVE_ANNOUNCED
|---- the same again ----------------->|  ignored: same number
|                                      |
|  100 ms have passed                  |  100 ms have passed
|  channel 11                          |  channel 11
|                                      |
~~~
{: #fig-move title="A Channel Move"}

In {{fig-move}}, B misses the first copy and acts on the second.  A device that hears none of the copies
stays on the old channel.

## Channel Survey

A TLE MAY offer a survey that reports, for a given channel and dwell
time, the fraction of time occupied by received frames.

# Abstract Service Interface

The service is described by abstract primitives.  How they are
realised (calls, callbacks, queues) is implementation-specific.

DATA.request:
: destination, data, acknowledgement (yes/no), retry limit, lifetime,
  tag, timestamp (yes/no).  Returns accepted, or refused (invalid
  argument, too long, full, lower layer refused).  The destination need not be a
  configured peer; the TLE then keeps the state it needs for the send, or refuses it as full.  If the lower layer refused, DATA.confirm with TX_FAIL MAY be issued as well.

DATA.confirm:
: tag, result ({{results}}), attempts, request time, result time.
  Issued exactly once per accepted request.  When a peer is removed, its outstanding sends end with NO_ACK.

DATA.indication:
: source, group addressed (yes/no), data, sequence number, RSSI,
  receive time, timestamp (if present).

EVENT.indication:
: event, peer (if any), value.  Events: CH_MOVE_ANNOUNCED, CH_CHANGED,
  STALL_SUSPECTED (the lower layer has not completed a transmission
  for a configured time), TX_REFUSED, CLOCK_BACK, PEER_UNRESPONSIVE,
  PEER_RESPONSIVE, PEER_RESTARTED, PEER_BUSY.  The value of
  CH_MOVE_ANNOUNCED is the new channel and the delay, that of CH_CHANGED the channel, and that of PEER_BUSY
  the time in ms.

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

# Protocol Constants {#constants}

| Name | Value |
|---|---|
| Wire version (Version field) | 0x01 |
| OI | EA:2D:31 |
| Protocol Number of ta-link | 0x01 |
| Network ID "any" | 0xFFFF |
| Maximum data length | 1400 octets (implementations may report less) |
| T_ack default | 2000 microseconds |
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

The Protocol Number is the same over any lower layer.  The defaults of T_ack, ACK_DELAY, E2E_WAIT,
and T_BACKSTOP, and the maximum data length, are chosen for 802.11 at
6 Mbit/s or faster; {{const-154}} gives the values for 802.15.4, {{const-2m}} those for 2 Mbit/s, and a
specification for a further lower layer may define others.


# ta-link over IEEE 802.15.4 {#over-154}

This section defines ta-link over the 2.4 GHz O-QPSK PHY of
{{IEEE802.15.4}}, which transmits at 250 kbit/s; {{over-2m}} defines it at 2 Mbit/s.  Everything in this
document that is not identified as specific to 802.11 ({{scope}})
applies unchanged, including the ta-link header, with the additions
and values given here.  Devices on 802.11 and devices on 802.15.4 do
not hear each other; a network uses one of them.

Channels are the channel numbers 11 to 26 of this PHY.  Devices do not
form or join a PAN: there is no coordinator, no beacon, and no
association.

## Frame {#frame-154}

A ta-link frame is an 802.15.4 Data frame.  Its MAC payload starts
with the Protocol Number and the OI ({{oi}}), followed by the ta-link
header.

~~~ ascii-art
+----+-----+-----+-------+--------+-------+----+---------+------+-----+
| FC | Seq | PAN | Dest. | Source | Proto.| OI | ta-link | rest | FCS |
|    |     | ID  |       |        | No.   |    | hdr     |      |     |
| 2  |  1  |  2  | 8 / 2 |   8    |   1   | 3  |    7    | 0..  |  2  |
+----+-----+-----+-------+--------+-------+----+---------+------+-----+
~~~
{: title="Frame Layout over 802.15.4 (lengths in octets)"}

| Field | Value |
|---|---|
| Frame Control (FC) | Data frame, frame version 0b01, PAN ID compression, no MAC security, no frame pending. Acknowledgement request (AR): see below |
| Sequence Number (Seq) | Starts at a random value and is incremented by one for each frame that the TLE hands to the lower layer, also for a further attempt. A retransmission by the link layer keeps the value. Not used by ta-link |
| PAN ID | The value of the Network ID field of the ta-link header. Only this one PAN ID is present, also when it is 0xFFFF |
| Destination | Individually addressed: extended address of the peer. Group addressed: short address 0xFFFF |
| Source | Extended address of the sending TLE |
{: title="MAC Header Fields over 802.15.4"}

In the order of transmission, the two octets of Frame Control are 61 DC in a frame with the AR bit, 41 DC in an individually
addressed frame without it, and 41 D8 in a group addressed frame.  A receiver ignores the frame pending bit (0x10 of the first
octet).  The reserved bit (0x80 of the first octet) is always sent as 0; a receiver MAY either ignore it or discard a frame in which it is 1.  A frame in which any other bit differs from these values fails check 1 of {{rx-154}}.

The FCS is the 16-bit CRC of {{IEEE802.15.4}}: polynomial x^16 + x^12 + x^5 + 1, initial value 0, the least significant bit of each octet
first, no inversion of the result, low octet first.  Radios usually add and check it in hardware.

The AR bit of the Frame Control field asks the link layer of the
receiver for an L-ACK.  It is not the AR flag of ta-link.  It MUST be 1
in individually addressed DATA frames, and MUST be 0 in ACK
frames and in group addressed frames.  L-ACKs for ACK frames would only
use airtime, because a lost T-ACK is recovered by a retransmission of
the DATA frame.

The Protocol Number is placed before the OI, unlike over 802.11,
because its value, 0x01, is in the range that {{RFC4944}} reserves for
frames that are not 6LoWPAN frames.  A 6LoWPAN node on the same PAN ID
therefore discards ta-link frames.

A TLE sets the PAN ID of its radio to its own Network ID; otherwise the
radio may discard frames for it and return no L-ACK.  A frame with the
PAN ID 0xFFFF contains no Source PAN ID field either; a MAC service that
adds one cannot be used for these frames.

## Addresses {#addr-154}

Link addresses are 48 bits long, as over 802.11.  In the MAC header, a
link address is carried as an extended (64-bit) address with the octets
0xFF and 0xFE inserted after its third octet: 02:00:00:00:00:01 becomes
02:00:00:FF:FE:00:00:01.  Like the other fields of the MAC header, it is transmitted with the least
significant octet first.

A TLE sets the extended address of its radio to this form of its own
link address.  If the device has no 48-bit address assigned to it, it
chooses one at random with the "locally administered" bit set and the
"group" bit clear, and keeps it.  A receiver MUST discard frames whose
source address does not have this form, and otherwise removes the two
octets.

## Reception {#rx-154}

The checks of {{rx}} apply, with these forms of checks 1 and 6:

* Check 1: the frame is a Data frame with frame version 0b01, with PAN ID
  compression, without MAC security, with an extended source address of the form in
  {{addr-154}}, and its MAC payload starts with the Protocol Number and
  the OI of {{oi}}, in this order.
* Check 6: the destination address is the extended address of the
  receiver or the short address 0xFFFF.

The PAN ID allows the radio to discard frames of other networks before
the TLE sees them.  The decision is made with the Network ID field
(check 5).  The PAN ID 0xFFFF is received by all devices, as the
Network ID 0xFFFF requires.

## Length

A frame has at most 127 octets from the Frame Control field to the FCS.
The maximum upper-layer data length is therefore 92 octets, or 88 when
the Timestamp field is present.  These limits also apply to group addressed frames, whose header is shorter.  A sender uses the Piggybacked ACK field
only if the frame stays within the limit.  ta-link does not divide data
into several frames.

## Channel Access {#access-154}

A TLE SHOULD check that the channel is clear before it transmits a
frame, by the clear channel assessment of {{IEEE802.15.4}}.  This
applies to all frames of ta-link, but not to L-ACKs, which the radio
sends by itself.

* The channel is checked at once, without a random delay, before the
  first attempt of a send and before every frame that is not a further
  attempt: ACK frames, each repetition of a CTRL frame, and DATA frames
  without the AR flag of ta-link.
* A further attempt of a send starts with a random delay, also after an
  L-ACK failure.
* When the channel is busy, the TLE waits for a random delay and checks
  again.
* A random delay is a random number of backoff periods, between 0 and
  2^BE - 1.  A backoff period is 320 microseconds.  BE is 2 for the
  first random delay of each transmission, and increases by one for each further
  one, up to 4.  Only a busy channel increases it: a missing
  acknowledgement does not, and each further attempt starts again with 2.
* When the channel was busy five times for one transmission, the frame
  is not transmitted.
  For an attempt of an acknowledged send, this counts as a failed
  attempt, and the next attempt follows without waiting for an
  acknowledgement; it is not reported as TX_FAIL.  Other frames are
  dropped; the result of a DATA frame without the AR flag of ta-link
  is still SENT.

~~~
First attempt, channel busy:

channel  [      frames of other devices      ]
         |        |             |                   |
A        check    check         check               check  [ DATA ]
         busy     busy          busy                clear
         |<------>|<----------->|<----------------->|
           BE = 2     BE = 3           BE = 4

Further attempt, channel clear:

         |<------>|
A          BE = 2 check  [ DATA, RT ]
                  clear
~~~
{: #fig-access title="Channel Access over 802.15.4"}

{{fig-access}} shows one attempt that finds the channel busy three times, and the start of a further attempt.
Each delay is random: with BE of 2, 3, and 4, it is at most 0.96 ms, 2.24 ms, and 4.8 ms.  The second part is
the same after a missing T-ACK and after an L-ACK failure.

Leaving out the delay before the first attempt lowers the latency by
about 1 ms on average compared with the default of {{IEEE802.15.4}}.
Senders that start at the same moment collide on their first attempt;
the delay before the next one usually separates them.

Between two frames that it transmits, a TLE keeps the interframe space
that {{IEEE802.15.4}} requires.  It is 640 microseconds after a frame of
more than 18 octets for which no L-ACK is requested.

Some radios cannot receive while they check the channel, and miss a
frame that starts at that moment.  Frequent checks therefore cost frames
of the peer.

The lower layer MUST complete each frame, or give it up, within
T_BACKSTOP after the TLE has handed it over.  A TLE therefore hands over
a frame only when the previous one is complete.  When several frames
wait, ACK frames SHOULD be handed over first; an ACK frame that waits
behind long DATA frames arrives after E2E_WAIT and causes a
retransmission.  With the values above,
one transmission takes at most about 23 ms, so the link layer SHOULD
make at most one retransmission of its own per attempt.

## Acknowledgement {#ack-154}

The radio of the receiver returns the L-ACK by itself.  Radios of this
kind usually report whether it arrived, so link-assisted mode is the
usual mode ({{modes}}).

The L-ACK contains only the 8-bit sequence number of the MAC header and
no address.  A sender can therefore take an L-ACK for a frame of another
sender for its own.  The rules of {{la-result}} cover this case.

A frame of maximum length occupies the channel for several
milliseconds, and an ACK frame can be delayed by that time or by other
networks.  Waits that are too short cause retransmissions of data that
has arrived; these occupy the channel further and can keep it congested.
Two rules therefore apply in both modes:

* E2E_WAIT and T_ack use the values of {{const-154}}.
* The wait for a T-ACK, including its jitter, SHOULD be doubled with each further attempt of
  the same send, up to 8 times the value for the first attempt.

In immediate mode, the following applies in addition:

* The receiver sends the T-ACK after its radio has finished sending the
  L-ACK.
* The sender counts T_ack from the end of its last transmission of the
  DATA frame, not from the request, because a frame of maximum length
  alone occupies the channel for 4.3 ms.  If the lower layer reports
  completion only after the L-ACK or its timeout, the sender MAY count
  from that report.  Round-trip samples for T_ack ({{tack}}) are
  measured from the same point.
* If the lower layer reports nothing within T_BACKSTOP, the attempt has
  failed.
* A sender SHOULD NOT send another DATA frame to a peer while it waits
  for a T-ACK from that peer, because the T-ACK could not be sent in
  time.  Sending to another peer meanwhile can also cause an unnecessary
  retransmission; whether to wait for that reason is a local choice.

## Values {#const-154}

These values replace those of {{timing}} and {{constants}}.  The other
values are the same as over 802.11.

| Name | Value over 802.15.4 |
|---|---|
| Maximum data length | 92 octets (88 with Timestamp) |
| T_ack default | 3500 microseconds, counted as in {{ack-154}} |
| ACK_DELAY | 8 ms |
| E2E_WAIT initial | ACK_DELAY + 22 ms |
| E2E_WAIT bounds | ACK_DELAY + 15 ms to 90 ms, before doubling |
| T_BACKSTOP | 60 ms |
{: title="Constants and Defaults over 802.15.4"}

They were derived from the airtime of the frames and checked with two
devices on the same desk ({{impl-status}}).  They have not been checked
with more devices or over longer distances.

# ta-link at 2 Mbit/s {#over-2m}

This section defines ta-link over a second PHY in the 2.4 GHz band,
which transmits 2 Mbit/s with GMSK.  The frames are those of
{{over-154}}, but take about one eighth of the time.  The modulation,
the channels, and the format of the PHY frame are taken from the MSK PHY
of {{IEEE802.15.4}} (Clause 18) at its data rate of 2000 kb/s.  Nothing else of that
standard is used beyond what this section and {{over-154}} state.  In
particular, there are no L-ACKs, and the times in this section are
defined by this document.  Following this section does not make a device
conform to {{IEEE802.15.4}}.

Everything in this document that is not identified as specific to
802.11 ({{scope}}) applies unchanged, with the additions and values given
here.  Devices that use this section, devices that use {{over-154}}, and
devices on 802.11 do not hear each other; a network uses one of the
three.  The rate is fixed: a TLE neither negotiates nor changes it.

## Physical Layer {#phy-2m}

| Property | Value |
|---|---|
| Modulation | Binary GMSK, Gaussian filter with BT = 0.5, modulation index 0.5 |
| Symbols | One bit per symbol, 2 Msymbol/s; an octet takes 4 microseconds |
| Frequencies | Channel center + 500 kHz for a bit of 1, - 500 kHz for a bit of 0 |
| Channels | Channel number n = 58, 60, 62, 64, 66, 68, 70, 72; center frequency 2405 + 5 * (n - 57) MHz, that is 2410, 2420, ... 2480 MHz |
{: title="Physical Layer at 2 Mbit/s"}

{{IEEE802.15.4}} also defines the odd channel numbers from 57 to 71 for
this PHY.  They are not used here, so that neighboring channels are
10 MHz apart.  The channel numbers appear in the service interface and in
Channel move, as over any lower layer.

The PHY frame has these fields, transmitted from left to right:

~~~ ascii-art
+----------+-----+-----+--------------------------------------+
| Preamble | SFD | PHR | PSDU: Frame Control field to FCS     |
| 4        | 2   | 1   | 5..127                               |
+----------+-----+-----+--------------------------------------+
                       |<------------ whitened -------------->|
~~~
{: title="PHY Frame at 2 Mbit/s (lengths in octets)"}

| Field | Value |
|---|---|
| Preamble | 32 bits, 1010...10, in the order of transmission |
| SFD | 1110 0110 1101 0000, in the order of transmission |
| PHR | Bits 0 to 6: length of the PSDU in octets, including the FCS.  Bit 7 (Extended PHR): 0 |
{: title="Fields of the PHY Frame"}

In the PHR and the PSDU, the least significant bit of each octet is
transmitted first.  The fields before the PSDU are not whitened; this includes the PHR.
A receiver discards a frame whose bit 7 of the PHR is 1.

The FCS has 2 octets and is calculated as in {{frame-154}}, before
whitening.

The PSDU, including the FCS, is whitened: each bit is combined by
exclusive or with the next bit of a sequence that starts anew for each
frame.  Bit k of the sequence, for k = 0, 1, 2, ..., is

~~~
s(k) = s(k-9) XOR s(k-4),   with s(-9) = ... = s(-1) = 1
~~~

The sequence starts with 0000 1111 0111 0000 1011 0011; as octets with the least
significant bit first, F0 0E CD.  A receiver repeats the operation to
recover the PSDU.  {{examples}} contains a frame before and after
whitening.

## Frame {#frame-2m}

The PSDU has the format of {{frame-154}}, with one difference: there are
no L-ACKs, so the AR bit of the Frame Control field MUST be 0 in all
frames.  A receiver ignores the AR bit and returns no L-ACK.

Addresses are carried as in {{addr-154}}, and the reception checks are
those of {{rx-154}}.  A receiver also discards a frame whose FCS is wrong.
Radios for this PHY often cannot do these checks in hardware;
the lower layer then does them in software.

A PSDU has at most 127 octets, so the maximum upper-layer data length is
the same as over 802.15.4: 92 octets, or 88 with the Timestamp field.  Such a frame
occupies the channel for 0.54 ms.

## Channel Access {#access-2m}

The rules of {{access-154}} apply, including the priority of ACK
frames and the limit of five busy checks, with a
backoff period of 160 microseconds instead of 320, and with the
following additions.  Times are counted from the end of a frame to the
start of the next one, unless stated otherwise.

* Interframe space: a TLE does not start a frame earlier than 130
  microseconds after the end of its own last frame, because
  receivers need this time until they can receive again.
* T-ACK first: a TLE sends the T-ACK for an individually addressed DATA
  frame at once.  If it starts within 400 microseconds after the end of
  that DATA frame, the TLE SHOULD send it without checking the channel, because the
  other rules keep the channel free for it.
* Room for the T-ACK: after the end of an individually addressed DATA
  frame with the AR flag of ta-link, the channel is left free for
  500 microseconds.  In this time, the TLE that sent the frame MUST NOT
  start any frame other than an ACK frame.  A TLE that hears such a frame
  for another TLE SHOULD NOT start any frame.  For the sender of the DATA frame, the
  time ends early when an ACK frame arrives.
* No T-ACK in that time: two TLEs have probably sent at the same moment.
  The sender adds a random delay, as for a busy channel, before it sends its next frame other
  than an ACK frame; otherwise both would collide again.  BE is 2 for this delay, however many T-ACKs
  were missing.  If that frame is a further attempt, this delay replaces the one with which
  the attempt would start.
* Taking turns: a TLE that receives an ACK frame, has two or more frames other than ACK
  frames waiting, and has received a DATA frame with the AR flag from
  any peer in the last 5 ms, SHOULD wait for 700 microseconds in addition
  to the interframe space before it sends the next of them.  The wait ends
  when a DATA frame with the AR flag for this TLE arrives.  Without this rule, the TLE whose
  radio starts faster can keep the channel to itself for as long as it has data waiting.

~~~
          end of DATA
             |
A  [ DATA ]  |               [ next frame ]
B            |   [ T-ACK ]
C            |   sends nothing               |  may send
             |                               |
             |<-->|  T-ACK starts within 400 us
             |<---------- 500 us ----------->|
~~~
{: #fig-room title="Room for the T-ACK"}

In {{fig-room}}, A sends a DATA frame with the AR flag to B, and C hears it.  A can send its next frame before the 500
microseconds are over, because the T-ACK has arrived; C waits for the whole time.

One transmission takes at most about 7 ms with these values.

## Acknowledgement {#ack-2m}

Without L-ACKs, link-assisted mode cannot be used.  All
sends use immediate mode ({{modes}}), and the HA flag is 0.  If a DATA frame with HA arrives all the same,
its T-ACK is sent immediately.

T_ack is counted from the end of the transmission of the DATA frame, and
round-trip samples ({{tack}}) are measured from the same point.  The wait for a T-ACK, including its jitter,
SHOULD be doubled with each further attempt of the same send, up to 8
times the value for the first attempt.  If the lower layer reports
nothing within T_BACKSTOP, the attempt has failed.

Several DATA frames to one peer may be unacknowledged at the same time,
within the limits of {{outstanding}}.  The rules of {{access-2m}} already leave room for each T-ACK, so
the advice in {{ack-154}} to wait for the T-ACK before the next DATA
frame does not apply.

## Values {#const-2m}

These values replace those of {{timing}} and {{constants}}.  The other
values are the same as over 802.11.

| Name | Value at 2 Mbit/s |
|---|---|
| Maximum data length | 92 octets (88 with Timestamp) |
| T_ack default | 1500 microseconds, counted as in {{ack-2m}} |
| T_BACKSTOP | 20 ms |
{: title="Constants and Defaults at 2 Mbit/s"}

When T_ack is adjusted ({{tack}}), a range of 700 to 5000 microseconds
is suitable.  ACK_DELAY and E2E_WAIT are not used, because they belong to
link-assisted mode.

The values were checked with two and three devices on the same desk
({{impl-status}}).  They have not been checked over longer distances.
The waits of 400 to 700 microseconds are set by the slowest radio
tested; a radio with a slower turnaround may need more.

# Implementation Status {#impl-status}
{:removeInRFC="true"}

This section records the status of known implementations of the
protocol defined by this specification at the time of posting, as
described in {{RFC7942}}.

Reference implementation:
: Available at
  <eref target="https://github.com/tadfmac/ta-link" brackets="angle"/>
  under the Apache License 2.0.  Release 0.1.6 implements this
  version: over 802.11, over 802.15.4, and at 2 Mbit/s.  Release 0.1.5
  implements 0.1.11, which differs only in that it has no {{over-2m}}.  The 802.11 part of both is that of
  release 0.1.4, which has been checked with unit tests, which include
  the 802.11 example frames in {{examples}}, and tested over the air
  between an ESP32-S3, an ESP32-C6, an ESP32-C3, and Linux (MT7612U),
  one of each, in all pairs (2026-12-30).  In immediate mode, a T-ACK arrived about 0.8 ms
  after the request in the median.  Releases 0.1.2 and 0.1.3 implement
  0.1.10, whose frames over 802.11 differ only in the value of the OI.  Release 0.1.1 implements 0.1.8, whose frames have no Protocol
  Number ({{oi}}); frames in that format were exchanged between two
  ESP32-C6 and between an ESP32-C6 and Linux (MT7612U), in both
  directions (2026-12-24).  Release 0.1.0 implements 0.1.6.  The
  measurements in this section were made with the format of 0.1.6,
  unless stated otherwise.  The implementation consists of a C99 core
  with no operating system dependency, with three hardware
  abstraction layers: for the ESP32, for Linux, and for IEEE 802.15.4 frames
  (described below).  The ESP32 layer supports ESP32-C6, ESP32-S3, and ESP32-C3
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

802.15.4:
: Release 0.1.5 of the reference implementation runs {{over-154}} on an
  ESP32-C6 and an EFR32MG24: the same core with a lower layer for each
  radio.  It has been tested between one of each on the same desk
  (2026-12-30).  The measurements below were made with an experimental
  version before it, with the same values; the round trips of the release
  differ by 0.1 ms or less.  The two devices were tested on the same desk, in
  both modes (2026-12-30).  With 10 octets of data every 25 ms, the round
  trip of a message and its reply was 5.5 ms in the median measured at the
  ESP32-C6 and 4.8 ms measured at the EFR32MG24, which reports reception
  earlier; with 92 octets, 10.7 ms and 10.2 ms.  Without added loss, the
  loads tested up to 92 octets every 25 ms from both sides, without
  replies, were delivered completely; 10 octets every 7 ms from both sides exceeded what the
  channel carried.  With 10 % and 30 % of the received frames discarded on purpose, no data was delivered twice.
: With three devices (two ESP32-C6 and one EFR32MG24) on the same desk,
  each sent 10 octets to the next one and got a reply, all at the same
  time.  With one such exchange per device every 50 ms, all were
  delivered; every 40 ms, 445 of 450; every 35 ms, 476 of 513.  After an
  overload, all were delivered again 1 s later at 60 ms.
: With one ESP32-C6 about 5 m away, 92 octets every 40 ms with a reply
  were delivered in 799 of 800 cases on channels 20 and 25, and in 789
  of 800 on channel 15, where many more attempts failed at a similar signal
  strength, probably because of interference.  Farther away (distance
  not measured), at -96 to -102 dBm, 25 to 100 of 100 were delivered.

2 Mbit/s:
: Release 0.1.6 of the reference implementation runs {{over-2m}} on
  nRF52840 and EFR32MG24, with the same core.  Two nRF52840 and one
  EFR32MG24 on the same desk were tested on channel 62, in all pairs
  and both directions (2026-12-31).  300 messages were sent for each direction and
  length, 10 ms after the reply to the previous one, and each got a reply.  The table
  gives the median time in milliseconds from the request until the T-ACK, and until the reply.

| Devices | 10 octets: T-ACK | Reply | 92 octets: T-ACK | Reply |
|---|---|---|---|---|
| nRF52840 to nRF52840 | 0.58 | 1.11 | 0.94 | 1.82 |
| EFR32MG24 to nRF52840 | 0.70 | 1.33 | 1.06 | 2.07 |
| nRF52840 to EFR32MG24 | 0.72 | 1.40 | 1.08 | 2.12 |
{: title="Times at 2 Mbit/s (milliseconds)"}

2 Mbit/s under load:
: Load was tested with a test program that uses the same code for the
  lower layer.  When two devices sent 40 octets to each other as fast as they
  could, 0 of 9,000 sends failed between two nRF52840 and 4 of 9,000
  between an nRF52840 and the EFR32MG24; without the rule for taking
  turns in {{access-2m}}, 2 to 7 % failed with the EFR32MG24.  With three devices, two of which sent to the third every
  5 ms, all of 4,000 were delivered; with each of the three sending to the next every
  10 ms and getting a reply, 2,997 of 3,000 were; every 5 ms was more than the channel
  carried.  With 20 % of the received frames discarded on purpose, about
  97 % were delivered, and none twice.  Longer distances have not been
  tested.

Conformance:
: The reference implementation sends and accepts Version 0x01 only,
  applies the reception
  checks of {{rx}}, and always uses the 0.1.4 addressing (Address 1 =
  destination; Address 3 = sender or broadcast).

Maturity:
: Experimental.  One implementation of the core on several platforms; the
  tests between them cover different chips, drivers, and processors,
  but not independently written code.  A second implementation, for tests only, was written from the text of this document
  without reference to the code of the first.  Both were connected on a computer, in simulated time, with
  losses, restarts, and Busy: every send ended with one result, nothing was delivered twice, and no undelivered data was reported as DELIVERED.  The same AI model
  wrote both, so this does not replace a test between implementations of different origin.

Known differences:
: The released core, ta-link 0.1.6, is older than this version of the specification and differs from it in
  these points.  It assigns the sequence number of a deferred send when the send is requested, so such a send
  can end after one attempt.  It processes the PA field of group addressed DATA frames and of DATA frames with Network ID 0xFFFF.  It
  answers a DATA frame that has AR but is too short to hold the Epoch field with a T-ACK, and processes the Epoch field of a CTRL frame without a
  Subtype.  It accepts CTRL frames with TS or PA set.  Its own frames are not affected by the last four.

# Security Considerations {#security}

This document defines no authentication, integrity protection, or
confidentiality.  Any station in radio range can read the frames and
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

* Link-layer acknowledgements: the 802.11 Ack is not authenticated
  either.  With early result ({{la-result}}), a forged or misdirected
  L-ACK makes the sender report DELIVERED before the T-ACK.  The same
  holds for the Ack of 802.15.4, which does not even contain an address.
  {{over-2m}} uses no L-ACKs.
* Denial of service: jamming and congestion of the shared 2.4 GHz band
  cannot be prevented by any protocol at this layer.
* Traffic analysis: addresses, Network ID, and the size and timing of
  frames are visible.

The Network ID only separates networks that share a channel.  It is
sent in the clear and MUST NOT be relied on for access control.

ta-link leaves these mechanisms out to stay small and to achieve the
lowest latency on constrained devices such as microcontrollers.  On
such hardware, encrypting and authenticating every frame in software
adds octets and processing time to every frame, which directly
increases the round-trip time.  An upper layer can protect its own
data end to end, with data origin authentication and replay
protection, but it cannot protect T-ACKs, Busy, Channel move, and the
Epoch field, which are not visible to it.  Flag 0x10 is reserved for a future extension that protects frames in the transport ({{flags}}).

Applicability: ta-link MUST NOT be used where loss or delay of data
can cause harm to people or property, for example safety-related
control, because no protocol at this layer can guarantee delivery on a
shared band.  ta-link MUST NOT carry data whose disclosure or forgery
can cause harm, for example access control, payment, or personal data,
unless the upper layer protects that data end to end.

# Privacy Considerations {#privacy}

This section follows the guidance of {{RFC6973}}.  ta-link is not
designed to resist fingerprinting.  What an observer in radio range
learns:

* The MAC addresses of the sender and the receiver.  Any 802.11 frame
  exposes them, and so does any ta-link frame over 802.15.4 or at 2 Mbit/s; how they are chosen does not
  prevent an observer present during use from seeing them.
* The Network ID and the wire version, which reveal that ta-link, and
  possibly which upper layer, is in use.
* The timing, size, and volume of traffic, which can reveal when a
  device is in use (for example, when an instrument is being played).
* The content of every frame, unless the upper layer encrypts it.

Upper layers may send identifiers that mean something to people, such
as a device name, a model name, or a label chosen by the user.  These
identify a device, and possibly its owner, far more directly than a
MAC address, and allow it to be recognized across sessions and places.
For example, {{MIMUZ-LINK}} sends a user-assigned label, a device
name, and a model name after each connection.  Such identifiers are
visible to anyone nearby.

ta-link does not attempt to prevent recognition by technical means.  It is intended for use under the following
operating assumptions, which upper-layer specifications and products
SHOULD state to users:

* Devices, including the device that others connect to (for example
  a bridge), are powered on only while they are in use.  A device
  that is powered on keeps transmitting (acknowledgements, keep-alive
  messages, and replies) even when no application data flows, so
  leaving it on allows an observer to detect and track it outside its
  period of use.
* Only trusted devices are paired or registered.
* Names and labels do not contain personal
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
Protocol Numbers are assigned by the holder of the OI.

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
7F EA 2D 31 01           Category 127, OI, Protocol Number
01 01 41 4C 4D 34 12     Version, DATA, AR|HA, Net, Seq
5A                       Epoch
90 3C 64                 Data
~~~

Deferred ACK for two DATA frames (Address 1 = 02:00:00:00:00:01,
Address 2 = Address 3 = 02:00:00:00:00:02):

~~~
7F EA 2D 31 01
01 02 00 4C 4D 34 12     Version, ACK, no flags, Net, 0x1234
35 12                    0x1235
~~~

Group addressed Busy of 14 ms (Address 1 = Address 3 = broadcast):

~~~
7F EA 2D 31 01
01 03 00 4C 4D 36 12     Version, CTRL, no flags, Net, Seq 0x1236
5A 02 0E 00              Epoch, Busy, 14 ms
~~~

The DATA frame above over 802.15.4, with MAC sequence number 0x10
({{frame-154}}):

~~~
61 DC 10                 Frame Control, MAC Sequence Number
4C 4D                    PAN ID
02 00 00 FE FF 00 00 02  Destination
01 00 00 FE FF 00 00 02  Source
01 EA 2D 31              Protocol Number, OI
01 01 41 4C 4D 34 12     Version, DATA, AR|HA, Net, Seq
5A                       Epoch
90 3C 64                 Data
2D C3                    FCS
~~~

The group addressed Busy above over 802.15.4, with MAC sequence number
0x11:

~~~
41 D8 11                 Frame Control, MAC Sequence Number
4C 4D                    PAN ID
FF FF                    Destination
01 00 00 FE FF 00 00 02  Source
01 EA 2D 31              Protocol Number, OI
01 03 00 4C 4D 36 12     Version, CTRL, no flags, Net, Seq 0x1236
5A 02 0E 00              Epoch, Busy, 14 ms
C6 4F                    FCS
~~~

The DATA frame above at 2 Mbit/s ({{over-2m}}), with MAC sequence number
0x10.  The AR bit of the Frame Control field and the HA flag are 0:

~~~
41 DC 10                 Frame Control, MAC Sequence Number
4C 4D                    PAN ID
02 00 00 FE FF 00 00 02  Destination
01 00 00 FE FF 00 00 02  Source
01 EA 2D 31              Protocol Number, OI
01 01 01 4C 4D 34 12     Version, DATA, AR, Net, Seq
5A                       Epoch
90 3C 64                 Data
EB 05                    FCS
~~~

The same frame as transmitted after the preamble and the SFD, with the
PSDU whitened:

~~~
26                       PHR (length 38), not whitened
B1 D2 DD BA 8F 1B 12 75 C3 16 1C B8 C9 2A 05 AA 40 E9 EC B6
04 DC 2D 9E 9D 62 D0 5E 56 28 38 8A F3 59 53 2D 1D D6
~~~

# Tests of an Implementation {#tests}

This appendix helps to check an implementation.  The tests follow from the rules of this document and add none;
if a test and the text differ, the text is right.

## How to Read the Tests

Each test starts with a newly started implementation under test, A, with the link address 02:00:00:00:00:01 and the Network ID 0x4D4C.
B (02:00:00:00:00:02) and C (02:00:00:00:00:03) are its configured peers.  The values are those for 802.11 ({{timing}}), with
jitter disabled.  A follows Channel moves.  A does not use link-assisted mode except in {{tests-link}}, and uses early result only
where the test says so.

Each line starts with the time in milliseconds.  The rest is one of these:

* "B>A" and octets: A receives this frame from B.  The octets start with the ta-link header.  "*" is the broadcast address.
* "A>B" and octets: A sends this frame.
* "do": the tester does this; for example, the upper layer requests a send, or the lower layer reports an L-ACK.
* "=": A signals this to its upper layer, for example received data, a result with the number of attempts, or an event.
  "data B -" is a DATA frame without data.

\[S] stands for the first sequence number that A assigns, as two octets, \[S+1] for the next one, and \[E] for the
epoch of A.  \[S+1..] in a line for several frames means that the number increases by one from frame to frame, starting with \[S+1].
Everything that A does is listed, except SENT results.  The order of lines with the same time is not specified.
A real implementation does everything slightly later than listed.

Over 802.11, a tester should also set the Retry bit in the frames to A, and put any address into Address 3 ({{machdr}}): neither changes the
outcome.

## Receiving {#tests-rx}

<!-- tests:rx -->
~~~
R1: DATA with AR; the same frame again; a retransmission of it
      0  B>A 01 01 01 4C 4D 10 00 5A 64
      0  A>B 01 02 00 4C 4D 10 00
      0  = data B 64
      1  B>A 01 01 01 4C 4D 10 00 5A 64
      1  A>B 01 02 00 4C 4D 10 00
      2  B>A 01 01 09 4C 4D 10 00 5A 64
      2  A>B 01 02 08 4C 4D 10 00
~~~

~~~
R2: No AR, number 0; empty data; Timestamp field; reserved flags
     0x20 and 0x80
      0  B>A 01 01 00 4C 4D 00 00 5A 64
      0  = data B 64
      1  B>A 01 01 01 4C 4D 11 00 5A
      1  A>B 01 02 00 4C 4D 11 00
      1  = data B -
      2  B>A 01 01 02 4C 4D 12 00 78 56 34 12 5A 64
      2  = data B 64
      3  B>A 01 01 A0 4C 4D 13 00 5A 64
      3  = data B 64
~~~

~~~
R3: Discarded: version, type, flag 0x10, Network ID, destination
      0  B>A 02 01 01 4C 4D 10 00 5A 64
      1  B>A 01 04 01 4C 4D 11 00 5A 64
      2  B>A 01 01 11 4C 4D 12 00 5A 64
      3  B>A 01 01 01 4C 4E 13 00 5A 64
      4  B>C 01 01 01 4C 4D 14 00 5A 64
~~~

~~~
R4: Discarded: too short for Epoch, for Timestamp and Epoch, for
     Piggybacked ACK and Epoch, for the header
      0  B>A 01 01 01 4C 4D 10 00
      1  B>A 01 01 03 4C 4D 11 00 78 56 34 12
      2  B>A 01 01 05 4C 4D 12 00 34 12
      3  B>A 01 01 01 4C 4D 13
~~~

~~~
R5: No T-ACK: group addressed, Network ID 0xFFFF
      0  B>* 01 01 01 4C 4D 10 00 5A 64
      0  = data B 64
      1  B>A 01 01 01 FF FF 11 00 5A 64
      1  = data B 64
~~~

~~~
R6: Duplicate window: older, the same again, 32 later, 32 older than
     the newest
      0  B>A 01 01 00 4C 4D 10 00 5A 61
      0  = data B 61
      1  B>A 01 01 00 4C 4D 0F 00 5A 62
      1  = data B 62
      2  B>A 01 01 00 4C 4D 0F 00 5A 62
      3  B>A 01 01 00 4C 4D 30 00 5A 63
      3  = data B 63
      4  B>A 01 01 00 4C 4D 11 00 5A 64
      4  = data B 64
      5  B>A 01 01 00 4C 4D 10 00 5A 61
      5  = data B 61
~~~

~~~
R7: The sequence number wraps
      0  B>A 01 01 00 4C 4D FF FF 5A 61
      0  = data B 61
      1  B>A 01 01 00 4C 4D 00 00 5A 62
      1  = data B 62
      2  B>A 01 01 00 4C 4D FF FF 5A 61
~~~

~~~
R8: Another epoch: the same number is new data
      0  B>A 01 01 00 4C 4D 10 00 5A 61
      0  = data B 61
      1  B>A 01 01 00 4C 4D 10 00 5B 62
      1  = event PEER_RESTARTED B
      1  = data B 62
~~~

~~~
R9: Deferred T-ACK: one ACK frame for two frames with HA
      0  B>A 01 01 41 4C 4D 10 00 5A 61
      0  = data B 61
      1  B>A 01 01 49 4C 4D 11 00 5A 62
      1  = data B 62
      2  A>B 01 02 08 4C 4D 10 00 11 00
~~~

~~~
R10: CTRL: Busy twice, then discarded or ignored: PA set, no
     Subtype, unknown Subtype, Network ID 0xFFFF
      0  B>* 01 03 00 4C 4D 10 00 5A 02 01 00
      0  = event PEER_BUSY B
      0  B>* 01 03 00 4C 4D 10 00 5A 02 01 00
      5  B>* 01 03 04 4C 4D 11 00 34 12 5A 02 01 00
      6  B>* 01 03 00 4C 4D 12 00 5B
      7  B>* 01 03 00 4C 4D 13 00 5A 7F 01 00
      8  B>* 01 03 00 FF FF 14 00 5A 02 01 00
~~~

~~~
R11: Eight numbers for one ACK frame: it is sent at once
      0  B>A 01 01 41 4C 4D 10 00 5A 61
      0  = data B 61
      0  B>A 01 01 41 4C 4D 11 00 5A 61
      0  = data B 61
      0  B>A 01 01 41 4C 4D 12 00 5A 61
      0  = data B 61
      0  B>A 01 01 41 4C 4D 13 00 5A 61
      0  = data B 61
      0  B>A 01 01 41 4C 4D 14 00 5A 61
      0  = data B 61
      0  B>A 01 01 41 4C 4D 15 00 5A 61
      0  = data B 61
      0  B>A 01 01 41 4C 4D 16 00 5A 61
      0  = data B 61
      0  B>A 01 01 41 4C 4D 17 00 5A 61
      0  = data B 61
      0  A>B 01 02 00 4C 4D 10 00 11 00 12 00 13 00
             14 00 15 00 16 00 17 00
~~~
<!-- end -->

## Sending in Immediate Mode, Busy, and Channel Move {#tests-tx}

<!-- tests:tx -->
~~~
S1: No T-ACK: three further attempts, then NO_ACK
      0  do send B 64 retries 3
      0  A>B 01 01 01 4C 4D [S] [E] 64
      2  A>B 01 01 09 4C 4D [S] [E] 64
      4  A>B 01 01 09 4C 4D [S] [E] 64
      6  A>B 01 01 09 4C 4D [S] [E] 64
      8  = result NO_ACK after 4
~~~

~~~
S2: T-ACKs that do not match: from another device, other number, TS
     set, odd length; then one that does
      0  do send B 64 retries 3
      0  A>B 01 01 01 4C 4D [S] [E] 64
    0.2  C>A 01 02 00 4C 4D [S]
    0.4  B>A 01 02 00 4C 4D [S+1]
    0.6  B>A 01 02 02 4C 4D [S] 00 00 00 00
    0.8  B>A 01 02 00 4C 4D [S] 00
      2  A>B 01 01 09 4C 4D [S] [E] 64
    2.5  B>A 01 02 00 4C 4D [S+1] [S]
    2.5  = result DELIVERED after 2
~~~

~~~
S3: Piggybacked ACK: not in a group addressed frame, not with
     Network ID 0xFFFF; in a frame to A
      0  do send B 64 retries 3
      0  A>B 01 01 01 4C 4D [S] [E] 64
    0.5  B>* 01 01 04 4C 4D 10 00 [S] 5A 61
    0.5  = data B 61
      1  B>A 01 01 04 FF FF 11 00 [S] 5A 62
      1  = data B 62
    1.5  B>A 01 01 04 4C 4D 12 00 [S] 5A 63
    1.5  = result DELIVERED after 1
    1.5  = data B 63
~~~

~~~
S4: The lifetime of 3 ms ends
      0  do send B 64 retries 3 lifetime 3
      0  A>B 01 01 01 4C 4D [S] [E] 64
      2  A>B 01 01 09 4C 4D [S] [E] 64
      3  = result EXPIRED after 2
~~~

~~~
S5: Window rule: 32 further numbers, no further attempt
      0  do send B 64 retries 3
      0  A>B 01 01 01 4C 4D [S] [E] 64
      1  do 32 group sends 7A
      1  = 32 frames A>* 01 01 00 4C 4D [S+1..] [E] 7A
      2  = result NO_ACK after 1
~~~

~~~
S6: Busy for 10 ms: the send waits, and gets its number when it is
     first attempted
      0  B>* 01 03 00 4C 4D 10 00 5A 02 0A 00
      0  = event PEER_BUSY B
      1  do send B 64 retries 3
      2  do 40 group sends 7A
      2  = 40 frames A>* 01 01 00 4C 4D [S+0..] [E] 7A
     10  A>B 01 01 01 4C 4D [S+40] [E] 64
     12  A>B 01 01 09 4C 4D [S+40] [E] 64
   12.5  B>A 01 02 08 4C 4D [S+40]
   12.5  = result DELIVERED after 2
~~~

~~~
S7: Busy ends early: with a Busy of 0 ms, and with a DATA frame
      0  B>* 01 03 00 4C 4D 10 00 5A 02 64 00
      0  = event PEER_BUSY B
      1  do send B 61 retries 0
      3  B>* 01 03 00 4C 4D 11 00 5A 02 00 00
      3  = event PEER_BUSY B
      3  A>B 01 01 01 4C 4D [S] [E] 61
      5  = result NO_ACK after 1
      6  B>* 01 03 00 4C 4D 12 00 5A 02 64 00
      6  = event PEER_BUSY B
      7  do send B 62 retries 0
      8  B>* 01 01 00 4C 4D 13 00 5A 63
      8  = data B 63
      8  A>B 01 01 01 4C 4D [S+1] [E] 62
     10  = result NO_ACK after 1
~~~

~~~
S8: A Busy longer than BUSY_MAX ends after 1000 ms
      0  B>* 01 03 00 4C 4D 10 00 5A 02 60 EA
      0  = event PEER_BUSY B
      1  do send B 64 retries 0
   1000  A>B 01 01 01 4C 4D [S] [E] 64
   1002  = result NO_ACK after 1
~~~

~~~
S9: Peer busy when the last wait ends: NO_ACK when it is available
     again
      0  do send B 64 retries 0
      0  A>B 01 01 01 4C 4D [S] [E] 64
      1  B>* 01 03 00 4C 4D 10 00 5A 02 0A 00
      1  = event PEER_BUSY B
     11  = result NO_ACK after 1
~~~

~~~
S10: Limit 2: PEER_UNRESPONSIVE once, after the second send without
     a T-ACK; then a T-ACK
      0  do send B 61 retries 0
      0  A>B 01 01 01 4C 4D [S] [E] 61
      2  = result NO_ACK after 1
      3  do send B 62 retries 0
      3  A>B 01 01 01 4C 4D [S+1] [E] 62
      5  = result NO_ACK after 1
      5  = event PEER_UNRESPONSIVE B
      6  do send B 63 retries 0
      6  A>B 01 01 01 4C 4D [S+2] [E] 63
      8  = result NO_ACK after 1
      9  do send B 64 retries 0
      9  A>B 01 01 01 4C 4D [S+3] [E] 64
    9.5  B>A 01 02 00 4C 4D [S+3]
    9.5  = result DELIVERED after 1
    9.5  = event PEER_RESPONSIVE B
~~~

~~~
S11: Channel move: the second copy changes nothing
      0  B>* 01 03 00 4C 4D 10 00 5A 01 0B 64 00
      0  = event CH_MOVE_ANNOUNCED B
      5  B>* 01 03 00 4C 4D 10 00 5A 01 0B 64 00
    100  = channel 11
    100  = event CH_CHANGED
~~~

~~~
S12: A announces Busy for 14 ms, then moves to channel 11 after 50
     ms
      0  do busy 14
      0  = 2 times A>* 01 03 00 4C 4D [S] [E] 02 0E 00
      1  do move 11 50
      1  = 3 times A>* 01 03 00 4C 4D [S+1] [E] 01 0B 32 00
     51  = channel 11
     51  = event CH_CHANGED
~~~
<!-- end -->

## Sending in Link-Assisted Mode {#tests-link}

These tests apply to implementations that offer link-assisted mode for sending.  Every implementation has to receive frames with the
HA flag (tests R9 and R11).

<!-- tests:link -->
~~~
L1: The L-ACK fails, then succeeds, then the T-ACK arrives
      0  do send B 64 retries 3
      0  A>B 01 01 41 4C 4D [S] [E] 64
    0.3  do L-ACK failure
    0.3  A>B 01 01 49 4C 4D [S] [E] 64
    0.6  do L-ACK success
    2.6  B>A 01 02 08 4C 4D [S]
    2.6  = result DELIVERED after 2
~~~

~~~
L2: L-ACK success without a T-ACK: the next attempt after E2E_WAIT;
     the last L-ACK fails
      0  do send B 64 retries 1
      0  A>B 01 01 41 4C 4D [S] [E] 64
    0.3  do L-ACK success
    6.3  A>B 01 01 49 4C 4D [S] [E] 64
    6.6  do L-ACK failure
    6.6  = result NO_ACK after 2
~~~

~~~
L3: No transmit status: the next attempt after T_BACKSTOP
      0  do send B 64 retries 1
      0  A>B 01 01 41 4C 4D [S] [E] 64
     30  A>B 01 01 49 4C 4D [S] [E] 64
     60  = result NO_ACK after 2
~~~

~~~
L4: Early result: one result only, although the T-ACK never arrives
      0  do send B 64 retries 1
      0  A>B 01 01 41 4C 4D [S] [E] 64
    0.3  do L-ACK success
    0.3  = result DELIVERED after 1
    6.3  A>B 01 01 49 4C 4D [S] [E] 64
    6.6  do L-ACK success
~~~

~~~
L5: The T-ACK that is waiting goes with a DATA frame to the same
     peer
      0  B>A 01 01 41 4C 4D 10 00 5A 61
      0  = data B 61
      1  do send B 64 retries 3
      1  A>B 01 01 45 4C 4D [S] 10 00 [E] 64
    1.3  do L-ACK success
    1.5  B>A 01 02 00 4C 4D [S]
    1.5  = result DELIVERED after 1
~~~
<!-- end -->

## Checklist

| What to check | Section | How |
|---|---|---|
| Frame format and octet order; reserved flags 0 | {{header}} | {{examples}} |
| Reception checks; a discarded frame has no effect | {{rx}} | R1 to R5, R10 |
| T-ACK for every DATA with AR, also for a duplicate | {{rx}} | R1, R9, R11 |
| Duplicates, epoch change | {{dup}} | R6 to R8 |
| Each accepted send has exactly one result | {{results}} | All S and L tests |
| Retries, lifetime, window rule | {{modes}}, {{dup}} | S1, S2, S4, S5 |
| Piggybacked ACK | {{piggyback}} | S3, L5 |
| Busy is announced, and obeyed for at most 1000 ms | {{busy}} | S6 to S9, S12 |
| Link-assisted mode, if offered | {{modes}} | L1 to L5 |
| Unresponsive peers; Channel move | {{unresponsive}}, {{chmove}} | S10 to S12 |
| First sequence number and epoch differ after each start; epoch not stored | {{header}}, {{dup}} | Start it several times and compare the first frames |
| No frame within T_BACKSTOP after the last frame before a restart | {{dup}} | Stop and start it at once |
| Peers that do not answer do not block sends to others | {{outstanding}} | Send to several absent peers and to one that is present |
| Over 802.15.4: frames, FCS, times, ACK frames first | {{over-154}} | {{examples}}; record the frames with a third radio |
| At 2 Mbit/s: whitening, and the times of 130, 400, 500, and 700 microseconds | {{over-2m}} | {{examples}}; record the frames with a third radio |
{: title="Checklist for an Implementation"}

These tests do not replace a test with another implementation over the air, with losses in both directions, restarts of both
devices, and several devices at the same time.  In such a test, count for each numbered message how often it was delivered and which result
was reported: nothing may be delivered twice while neither device restarts, and a message that was never delivered may be reported as DELIVERED only with early result ({{la-result}}).

# Design Rationale and Impact on the Upper Layer

| Decision | Benefit to the upper layer | Cost or caution |
|---|---|---|
| Destination only in Address 1 (new in 0.1.4) | 6 octets (8 microseconds at 6 Mbit/s) shorter; round-trip median about 15 to 20 microseconds lower | Not interoperable with 0.1.3; all devices must be updated together |
| All individually addressed frames use Address 1 = destination (new in 0.1.4) | The link layer recovers lost frames within microseconds | Link-layer retries use airtime that the transport does not count |
| Address 3 = sender (individual), broadcast (group) | Matches what common 802.11 implementations expect: some drop group addressed Action frames whose Address 3 is not the wildcard, some handle individual frames faster when Address 3 is the sender | Receivers must not use Address 3 |
| Link-assisted mode with deferred T-ACK (new in 0.1.4) | Same timing as link-layer-only transports; does not collapse under load; in a stress test (two senders, about 4,000 frames per second), the delivered count matched the received count | One extra ACK frame about 2 ms later; false link successes cause retransmissions (2 to 3% of sends at about 1,000 frames per second, about 7% at about 4,000) |
| T-ACK required after L-ACK success | Losses after the link layer are recovered | With early result, recovery is internal; unrecovered cases are only counted |
| Immediate mode kept | Works without transmit status | Can collapse under heavy load |
| T_ack 2000 microseconds (800 before 0.1.11), interval not increased | Few needless retransmissions; recovery in about 2 ms per retry | The upper layer limits load |
| Jitter | Senders that failed together do not collide again | +0.1 ms average on retries |
| NO_ACK means unknown | - | Resending after NO_ACK may create a duplicate (discarded) |
| No encryption or authentication (0.1.10) | Shortest frames, lowest latency, and a small implementation; the upper layer can protect its data end to end | Anyone in range can read and forge frames ({{security}}) |
| No ordering | A retry does not delay later data | The upper layer reorders if needed |
| W per peer, R reserved slots | Fixed memory; unresponsive peers do not block others | "Full" refusals when many peers are slow |
| 7-octet header, no Magic field (new in 0.1.8) | T-ACK for one DATA 4 octets shorter (84 to 76 microseconds at 6 Mbit/s); DATA 1 octet shorter | The lower layer has to identify ta-link frames and report exact lengths. Not interoperable with 0.1.7 and earlier |
| Protocol Number separate from the Version field (new in 0.1.9) | None directly; another protocol can use the same OI, and each protocol numbers its versions without consulting the others | 1 octet per frame: 0 or 4 microseconds at 6 Mbit/s (T-ACK for one DATA: 76 to 80). Not interoperable with 0.1.8 |
| 802.15.4: Protocol Number and OI at the start of the payload, not in an Information Element (new in 0.1.11) | Radios return the L-ACK in hardware, and the frame is 4 octets shorter | A frame of another protocol that starts with the same 4 octets cannot be told apart |
| 802.15.4: no random delay before the first attempt (new in 0.1.11) | About 1 ms less latency | Senders that start together collide once |
| 802.15.4: data of at most 92 octets (new in 0.1.11) | - | The upper layer has to split or shorten longer messages |
| 2 Mbit/s: a fixed second rate instead of negotiated rates (new in 0.1.12) | Round trip of a small message about 1.1 to 1.4 ms instead of about 5 ms at 250 kbit/s | Devices with different rates do not hear each other; the range is probably shorter |
| 2 Mbit/s: frames of 802.15.4 (new in 0.1.12) | Same data length, addresses, and Network ID as over 802.15.4 | 21 octets (84 microseconds) of MAC header in individually addressed frames |
| 2 Mbit/s: immediate mode only (new in 0.1.12) | Works with radios that cannot return an L-ACK by themselves | Loss on the link layer is recovered after T_ack, in about 2 ms |
| 2 Mbit/s: a sender with several frames waiting leaves room for its peer (new in 0.1.12) | Both directions get through when both devices send continuously | A long run of data takes longer while the peer also sends: at one message every 4 ms from both sides, the round trip with an EFR32MG24 rose from about 1.4 to about 6 ms |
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
* Increasing retry interval by default: 30 ms instead of 8 ms to give
  up after 3 retries; kept as an option.
* In-order delivery: one retry would delay all later data.
* ACK_DELAY near 0: more ACK frames, collapse under load.
* Authenticated encryption in the transport (0.1.5 to 0.1.9): it added
  a handshake, key handling, and about 160 microseconds per radio round
  trip on an ESP32.  It was removed, among other reasons, to keep the
  protocol small.  Flag 0x10, the former SEC flag, is reserved for a future security
  extension in a separate specification ({{flags}}).
* Assigning values of the Version field to other protocols that use
  the same OI: one octet shorter, but every new version of each
  protocol would have to be coordinated with all the others, and a
  missed check would give two formats the same value.
* A separate OI for each protocol: an OI identifies an organization.

# Open Issues

1. (Resolved in 0.1.11: the Organization Identifier is a Company ID.)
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
12. 802.15.4: the values of {{const-154}} and the rules for channel
    access need tests with more than two devices, over longer distances,
    and near Zigbee and Thread networks.
13. Other lower layers: link addresses are kept at 48 bits so that a
    device attached to two lower layers could relay frames between
    them.  Whether such relaying belongs in ta-link or in the upper
    layer is open.
14. 2 Mbit/s: {{over-2m}} needs tests over longer distances, with other radios, and
    near other networks.  With three devices that all send as fast as
    they can, 4 to 11 % of the sends of two of them failed; whether the
    rules of {{access-2m}} should cover this load is open.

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

0.1.9 (2026-12-25):
: New frame format, not interoperable with 0.1.8 and earlier.  A
  Protocol Number (1 octet, 0x01 for ta-link) is added between the OI
  and the ta-link header, so that other protocols can use the same OI
  and each protocol numbers its versions independently.  The ta-link
  header, the procedures, and the SEC computation (nonce and tag) are
  unchanged, and the wire version remains 1.  The example frames are
  updated.

0.1.10 (2026-12-27):
: The optional authenticated encryption (SEC) added in 0.1.5 is
  removed, with its section, CTRL subtypes, events, constants, and
  example frames.  Busy and Channel move are always group addressed.
  The SEC flag (0x10) is reserved, and frames in which it is set are
  discarded.  Security and Privacy Considerations are rewritten.
  Frames and procedures without SEC are unchanged; the wire version is
  unchanged.

0.1.11 (2026-12-30):
: ta-link over IEEE 802.15.4 added ({{over-154}}), with example frames
  and design decisions.  Corrected the window rule of {{dup}}: a
  retransmission is not allowed after 32 or more newer sequence numbers;
  the text said more than 32, with which a receiver could deliver a frame
  twice.  Clarified that the lifetime is counted from the request, that
  the number of Channel move frames is the total, and how short CTRL
  frames are handled.  The OI is now the Company ID EA:2D:31 instead of the
  provisional 32:22:E5, so frames do not interoperate with 0.1.10 and
  earlier.  The default T_ack over 802.11 is 2000 microseconds instead of
  800, which was shorter than many T-ACKs take and caused needless
  retransmissions.  Nothing else changes in frames over 802.11; the wire version is
  unchanged.

0.1.12 (2026-12-31):
: ta-link at 2 Mbit/s with GMSK added ({{over-2m}}), with an example frame
  and design decisions.  Frames and procedures over 802.11 and over
  802.15.4 are unchanged; the wire version is unchanged.

0.1.13 (2027-01-01, draft-01):
: Diagrams added for both acknowledgement modes, the piggybacked acknowledgement, a
  restart, Busy, Channel move, the channel access over 802.15.4 and at 2 Mbit/s, and the results of a send.
  Clarified after a second implementation was written from the text alone: the second octet of Frame
  Control on receipt, when sequence numbers are assigned, TS and PA outside individually addressed DATA
  frames, frames from senders that are not configured peers, sends while the peer is busy, when a send ends while the peer is busy, which sends count for
  PEER_UNRESPONSIVE, repetitions of Channel move, refused further attempts, the RT flag and the PA field in retransmissions, and the
  FCS and Frame Control over 802.15.4.  Flag 0x10, the former SEC flag, is now reserved explicitly for a future security
  extension; it is handled as before.  An appendix with tests of an implementation is added.  The frame formats and the wire version are unchanged.

# Acknowledgments
{:numbered="false"}

ESP-NOW {{ESPNOW}} showed that a connectionless low-latency transport
directly over 802.11 is valuable for musical instruments, and ta-link
builds on that experience; the wish to offer such a transport under
open terms, unlike licensed technologies such as Bluetooth, is the
origin of this work.

This protocol was designed and implemented with the help of an AI
coding assistant.
