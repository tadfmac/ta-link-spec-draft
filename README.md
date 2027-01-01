# ta-link

**A low-latency connectionless transport for short-range radio links**

[日本語は下にあります](#日本語)

ta-link is a thin transport that carries small datagrams (for example MIDI messages) between nearby devices with low latency (round trips of about 1 ms over 802.11 in the author's measurements), directly over the link layer, without an access point and without IP. This specification defines it over IEEE 802.11 (Vendor-Specific Action frames), over IEEE 802.15.4 at 2.4 GHz and 250 kbit/s (Data frames, with round trips of about 5 ms), and with the same frames at 2 Mbit/s (GMSK, with round trips of about 1 to 2 ms); the parts that depend on the lower layer are identified, so that others can be added later. It aims to be an open alternative to vendor-specific transports such as ESP-NOW: anyone may implement it without fee or membership.

ta-link does not encrypt or authenticate frames; an upper layer that needs protection has to provide it. The optional encryption of versions 0.1.5 to 0.1.9 was removed in 0.1.10.

This repository contains the specification only. The reference implementation (C99 core, for ESP32, Linux, nRF52840, and EFR32MG24; Apache License 2.0) is in [tadfmac/ta-link](https://github.com/tadfmac/ta-link).

**Read online: [https://tadfmac.github.io/ta-link-spec-draft/](https://tadfmac.github.io/ta-link-spec-draft/)** (English, and the Japanese translation)

## Status

Specification version 0.1.12 was submitted to the IETF as an individual Internet-Draft, [draft-kodama-talink-00](https://datatracker.ietf.org/doc/draft-kodama-talink/), on 2026-12-31. The submitted text is tagged `draft-kodama-talink-00` in this repository. An Internet-Draft is a working document, not a standard, and the IETF has not endorsed it.

This repository holds the **editor's copy**, where the next revision (-01) is prepared. It can be ahead of the submitted revision.

| | |
|---|---|
| Specification version | 0.1.13 (draft of -01, not submitted) |
| Wire version (Version field) | 1 (0x01) |
| Intended status | Experimental |

Each specification version is tagged in this repository (for example `v0.1.5`). The wire version changes only when frames become incompatible (Section 1.4). In 0.1.8 the frame format changed and the wire version was numbered again from 1. In 0.1.9 (not published here) a Protocol Number was added to each frame, so 0.1.10 does not interoperate with 0.1.8 and earlier, although the wire version is still 1. In 0.1.11 the provisional Organization Identifier was replaced by the Company ID EA:2D:31, so 0.1.11 does not interoperate with 0.1.10 and earlier either (see the Change Log). The reference implementation uses it from release 0.1.4. 0.1.12 adds ta-link at 2 Mbit/s (Section 14) and does not change the frames over the other lower layers, so it interoperates with 0.1.11 there. Release 0.1.6 of the reference implementation implements it. 0.1.13 adds diagrams and tests for implementations (Appendix B), and clarifies rules that were ambiguous. The frame formats are unchanged, and it interoperates with 0.1.12. Section 15 lists the few points in which release 0.1.6 differs from 0.1.13.

## Files

| File | Content |
|---|---|
| [`draft-kodama-talink-01.md`](draft-kodama-talink-01.md) | Source (kramdown-rfc). **The English text is normative.** |
| [`out/draft-kodama-talink-01.txt`](out/draft-kodama-talink-01.txt), [`.html`](out/draft-kodama-talink-01.html), [`.xml`](out/draft-kodama-talink-01.xml) | Rendered draft |
| [`draft-kodama-talink-01.ja.md`](draft-kodama-talink-01.ja.md), [`out/draft-kodama-talink-01.ja.html`](out/draft-kodama-talink-01.ja.html) | Unofficial Japanese translation |
| [`tools/render_ja.py`](tools/render_ja.py) | Renders the Japanese translation to HTML with the same style |
| [`CONTRIBUTING.md`](CONTRIBUTING.md), [`CONTRIBUTING.ja.md`](CONTRIBUTING.ja.md) | How to contribute, and the terms (English is authoritative) |
| [`index.html`](index.html) | Top page of the GitHub Pages site |

## License and patents

- The text of this specification (the drafts, the translation, and the rendered files in `out/`) is licensed under the [Creative Commons Attribution 4.0 International License (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). See [LICENSE](LICENSE). Copyright (c) 2026 Hideyuki Kodama (TripArts Music).
- `tools/render_ja.py` is licensed under the MIT License. See [tools/LICENSE](tools/LICENSE).
- **The author does not assert any patent rights against implementations of this specification.** Anyone may implement it without fee or membership. (CC BY 4.0 itself does not cover patents, so this is stated separately.) The full promise, and the one asked of contributors, is in [CONTRIBUTING.md](CONTRIBUTING.md).
- The IETF Trust provisions (BCP 78, BCP 79) also apply to the submitted Internet-Draft. The author keeps the copyright, so the CC BY 4.0 license of this copy is not affected.

## Rendering

English (needs [kramdown-rfc](https://github.com/cabo/kramdown-rfc) and [xml2rfc](https://pypi.org/project/xml2rfc/)):

```sh
kramdown-rfc draft-kodama-talink-01.md > draft-v2.xml
xml2rfc --v2v3 draft-v2.xml -o out/draft-kodama-talink-01.xml
xml2rfc --text --html out/draft-kodama-talink-01.xml
```

Japanese (after the English HTML; needs `pip install markdown`):

```sh
python3 tools/render_ja.py draft-kodama-talink-01.ja.md out/draft-kodama-talink-01.html out/draft-kodama-talink-01.ja.html
```

## Feedback

Please use the issue tracker of this repository.

## Acknowledgments

ESP-NOW showed that a connectionless low-latency transport directly over 802.11 is valuable for musical instruments, and ta-link builds on that experience. The wish to offer such a transport under open terms, unlike licensed technologies such as Bluetooth, is the origin of this work. The protocol was designed and implemented with the help of an AI coding assistant.

---

## 日本語

ta-link は、近くにある機器どうしが、小さなデータグラム（MIDI メッセージなど）を低遅延でやりとりするための、薄いトランスポートです。著者の測定では、802.11 の上で往復約 1 ms です。アクセスポイントも IP も使わず、リンク層の上で直接動きます。この仕様は、IEEE 802.11 の上での動作（ベンダー固有のアクションフレーム）、2.4 GHz・250 kbit/s の IEEE 802.15.4 の上での動作（データフレーム、往復約 5 ms）と、同じフレームを使う 2 Mbit/s での動作（GMSK、往復約 1〜2 ms）を定めます。下位層に依存する部分を示してあるので、ほかの下位層を後から追加できます。ESP-NOW のようなベンダー独自のトランスポートに代わる、オープンな選択肢を目指しています。誰でも、費用も会員資格もなしに実装できます。

ta-link は、フレームの暗号化も認証もしません。保護が必要な場合は、上位層で用意する必要があります。0.1.5〜0.1.9 にあったオプションの暗号化は、0.1.10 で削除しました。

このリポジトリにあるのは、仕様だけです。リファレンス実装（C99 のコア、ESP32・Linux・nRF52840・EFR32MG24 用。Apache License 2.0）は [tadfmac/ta-link](https://github.com/tadfmac/ta-link) にあります。

**ブラウザーで読む：[https://tadfmac.github.io/ta-link-spec-draft/](https://tadfmac.github.io/ta-link-spec-draft/)**（英語と日本語訳）

### 状態

仕様バージョン 0.1.12 を、個人の Internet-Draft（[draft-kodama-talink-00](https://datatracker.ietf.org/doc/draft-kodama-talink/)）として、2026-12-31 に IETF へ提出しました。提出した版には、このリポジトリでタグ `draft-kodama-talink-00` を付けています。Internet-Draft は作業中の文書です。標準ではなく、IETF が承認したものでもありません。

このリポジトリにあるのは**編集中の版**で、次の改訂（-01）を準備する場所です。提出した版より先に進んでいることがあります。

- 仕様バージョン：0.1.13（-01 の下書き。未提出）
- ワイヤーバージョン（バージョンフィールド）：1（0x01）
- 想定する位置付け：Experimental（実験的）

このリポジトリには、仕様バージョンごとにタグ（例：`v0.1.5`）を付けます。ワイヤーバージョンは、フレームの互換性がなくなるときだけ変わります（1.4 節）。0.1.8 でフレームフォーマットを変え、ワイヤーバージョンを 1 から付け直しました。0.1.9（ここでは公開していません）で、フレームにプロトコル番号を追加しました。そのため、ワイヤーバージョンは 1 のままですが、0.1.10 は 0.1.8 以前と相互運用できません。0.1.11 では、仮の組織識別子を Company ID の EA:2D:31 に替えました。そのため、0.1.11 も 0.1.10 以前とは相互運用できません（付録 F の変更履歴を参照）。リファレンス実装は、リリース 0.1.4 から、この識別子を使っています。0.1.12 では、2 Mbit/s での動作（14 章）を追加しました。ほかの下位層のフレームは変わらないので、そこでは 0.1.11 と相互運用できます。リファレンス実装は、リリース 0.1.6 が 0.1.12 に対応しています。0.1.13 では、図と、実装の試験（付録 B）を追加し、あいまいだった規則をはっきりさせました。フレームフォーマットは変わらず、0.1.12 と相互運用できます。リリース 0.1.6 が 0.1.13 と違う点は、15 章に書いてあります。

### ファイル

- `draft-kodama-talink-01.md`：原稿（kramdown-rfc）。**英語版が正です。**
- `out/`：清書（テキスト、HTML、XML）と、日本語訳の HTML
- `draft-kodama-talink-01.ja.md`：日本語訳（非公式）
- `tools/render_ja.py`：日本語訳を、英語版と同じ見た目の HTML にするツール
- [`CONTRIBUTING.ja.md`](CONTRIBUTING.ja.md)：貢献の方法と条件（[英語版](CONTRIBUTING.md)が正）

### ライセンスと特許

- この仕様の文書（原稿、日本語訳、`out/` の清書）は、[クリエイティブ・コモンズ 表示 4.0 国際（CC BY 4.0）](https://creativecommons.org/licenses/by/4.0/deed.ja)で提供します。[LICENSE](LICENSE) を参照してください。Copyright (c) 2026 Hideyuki Kodama (TripArts Music)。
- `tools/render_ja.py` は MIT License です。[tools/LICENSE](tools/LICENSE) を参照してください。
- **著者は、この仕様の実装に対して特許の権利を主張しません。** 誰でも、費用も会員資格もなしに実装できます（CC BY 4.0 は特許を対象にしていないので、別に書いています）。約束の全文と、貢献する方にお願いする約束は、[CONTRIBUTING.ja.md](CONTRIBUTING.ja.md) にあります。
- 提出した Internet-Draft には、IETF Trust の規定（BCP 78、BCP 79）も適用されます。著作権は著者に残るので、この版の CC BY 4.0 ライセンスには影響しません。

### フィードバック

このリポジトリの issue にお寄せください。

### 謝辞

ESP-NOW は、802.11 の上で直接動く、コネクションレスで低遅延のトランスポートが、楽器にとって価値があることを示しました。ta-link は、その経験を土台にしています。このようなトランスポートを、Bluetooth のようなライセンスの必要な技術とは違う、オープンな条件で提供したいという思いが、この仕事の出発点です。このプロトコルは、AI のコーディングアシスタントの助けを借りて設計し、実装しました。
