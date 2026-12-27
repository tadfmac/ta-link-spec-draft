# ta-link

**A low-latency connectionless transport for short-range radio links**

[日本語は下にあります](#日本語)

ta-link is a thin transport that carries small datagrams (for example MIDI messages) between nearby devices with low latency (round trips of about 1 ms over 802.11 in the author's measurements), directly over the link layer, without an access point and without IP. This specification defines it over IEEE 802.11 (Vendor-Specific Action frames); the parts that depend on 802.11 are identified, so that other lower layers can be added later. It aims to be an open alternative to vendor-specific transports such as ESP-NOW: anyone may implement it without fee or membership.

ta-link does not encrypt or authenticate frames; an upper layer that needs protection has to provide it. The optional encryption of versions 0.1.5 to 0.1.9 was removed in 0.1.10.

This repository contains the specification only. The reference implementation (C99 core, ESP32 and Linux; Apache License 2.0) is in [tadfmac/ta-link](https://github.com/tadfmac/ta-link).

**Read online: [https://tadfmac.github.io/ta-link-spec-draft/](https://tadfmac.github.io/ta-link-spec-draft/)** (English, and the Japanese translation)

## Status

This is the **editor's copy** of an individual Internet-Draft, written in the IETF format. **It has not been submitted to the IETF yet**, and it is changing often. The boilerplate in the rendered text ("This Internet-Draft is submitted ...", the datatracker link) describes the document as it will be once submitted.

| | |
|---|---|
| Specification version | 0.1.10 |
| Wire version (Version field) | 1 (0x01) |
| Intended status | Experimental |

Each specification version is tagged in this repository (for example `v0.1.5`). The wire version changes only when frames become incompatible (Section 1.4). In 0.1.8 the frame format changed and the wire version was numbered again from 1. In 0.1.9 (not published here) a Protocol Number was added to each frame, so 0.1.10 does not interoperate with 0.1.8 and earlier, although the wire version is still 1 (see the Change Log).

## Files

| File | Content |
|---|---|
| [`draft-kodama-talink-00.md`](draft-kodama-talink-00.md) | Source (kramdown-rfc). **The English text is normative.** |
| [`out/draft-kodama-talink-00.txt`](out/draft-kodama-talink-00.txt), [`.html`](out/draft-kodama-talink-00.html), [`.xml`](out/draft-kodama-talink-00.xml) | Rendered draft |
| [`draft-kodama-talink-00.ja.md`](draft-kodama-talink-00.ja.md), [`out/draft-kodama-talink-00.ja.html`](out/draft-kodama-talink-00.ja.html) | Unofficial Japanese translation |
| [`tools/render_ja.py`](tools/render_ja.py) | Renders the Japanese translation to HTML with the same style |
| [`CONTRIBUTING.md`](CONTRIBUTING.md), [`CONTRIBUTING.ja.md`](CONTRIBUTING.ja.md) | How to contribute, and the terms (English is authoritative) |
| [`index.html`](index.html) | Top page of the GitHub Pages site |

## License and patents

- The text of this specification (the drafts, the translation, and the rendered files in `out/`) is licensed under the [Creative Commons Attribution 4.0 International License (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). See [LICENSE](LICENSE). Copyright (c) 2026 Hideyuki Kodama (TripArts Music).
- `tools/render_ja.py` is licensed under the MIT License. See [tools/LICENSE](tools/LICENSE).
- **The author does not assert any patent rights against implementations of this specification.** Anyone may implement it without fee or membership. (CC BY 4.0 itself does not cover patents, so this is stated separately.) The full promise, and the one asked of contributors, is in [CONTRIBUTING.md](CONTRIBUTING.md).
- When the document is submitted as an Internet-Draft, the IETF Trust provisions (BCP 78, BCP 79) also apply to that submission. The author keeps the copyright, so the CC BY 4.0 license of this copy is not affected.

## Rendering

English (needs [kramdown-rfc](https://github.com/cabo/kramdown-rfc) and [xml2rfc](https://pypi.org/project/xml2rfc/)):

```sh
kramdown-rfc draft-kodama-talink-00.md > out/draft-kodama-talink-00.xml
xml2rfc --text --html out/draft-kodama-talink-00.xml
```

Japanese (after the English HTML; needs `pip install markdown`):

```sh
python3 tools/render_ja.py draft-kodama-talink-00.ja.md out/draft-kodama-talink-00.html out/draft-kodama-talink-00.ja.html
```

## Feedback

Please use the issue tracker of this repository.

## Acknowledgments

ESP-NOW showed that a connectionless low-latency transport directly over 802.11 is valuable for musical instruments, and ta-link builds on that experience. The wish to offer such a transport under open terms, unlike licensed technologies such as Bluetooth, is the origin of this work. The protocol was designed and implemented with the help of an AI coding assistant.

---

## 日本語

ta-link は、近くの機器どうしが、小さなデータ（MIDI のメッセージなど）を、低い遅延（著者の計測で、802.11 の上で往復約 1 ms）でやり取りするための、薄いトランスポートです。アクセスポイントも IP も使わず、リンク層の上に直接置きます。この仕様は IEEE 802.11（ベンダー固有のアクションフレーム）の上で定めます。802.11 に依る部分を示してあるので、ほかの下位層を後から足せます。ESP-NOW のような会社独自のトランスポートに代わる、オープンなものを目指しています。誰でも、費用も会員の資格もなしに実装できます。

ta-link はフレームの暗号化も認証もしません。守りが要る上位層は、自分で用意します。0.1.5〜0.1.9 にあった任意の暗号化は、0.1.10 で外しました。

このリポジトリは仕様だけを置きます。リファレンス実装（C99 のコア、ESP32 と Linux。Apache License 2.0）は [tadfmac/ta-link](https://github.com/tadfmac/ta-link) にあります。

**ブラウザーで読む：[https://tadfmac.github.io/ta-link-spec-draft/](https://tadfmac.github.io/ta-link-spec-draft/)**（英語と日本語訳）

### 状態

これは個人の Internet-Draft の**編集中の版**で、IETF の形で書いています。**まだ IETF には提出しておらず**、頻繁に変わります。清書の中の定型の文（「This Internet-Draft is submitted ...」や datatracker へのリンク）は、提出した後の文書としての書き方です。

- 仕様の版：0.1.10
- ワイヤーの版（版の欄）：1（0x01）
- 想定する位置付け：Experimental（実験的）

仕様の版ごとに、このリポジトリにタグ（例：`v0.1.5`）を打ちます。ワイヤーの版は、フレームが通じなくなる変更のときだけ変わります（1.4 節）。0.1.8 でフレームの形を変え、ワイヤーの版を 1 から付け直しました。0.1.9（ここでは公開していません）でフレームにプロトコル番号を足したので、ワイヤーの版は 1 のままですが、0.1.10 は 0.1.8 以前とは通じません（変更の履歴を参照）。

### ファイル

- `draft-kodama-talink-00.md`：原稿（kramdown-rfc）。**英語が正です。**
- `out/`：清書（テキスト、HTML、XML）と、日本語訳の HTML
- `draft-kodama-talink-00.ja.md`：日本語訳（非公式）
- `tools/render_ja.py`：日本語訳を、英語版と同じ見た目の HTML にする
- [`CONTRIBUTING.ja.md`](CONTRIBUTING.ja.md)：貢献のしかたと条件（[英語版](CONTRIBUTING.md)が正）

### 許諾と特許

- この仕様の文書（原稿、日本語訳、`out/` の清書）は、[クリエイティブ・コモンズ 表示 4.0 国際（CC BY 4.0）](https://creativecommons.org/licenses/by/4.0/deed.ja)で提供します。[LICENSE](LICENSE) を見てください。Copyright (c) 2026 Hideyuki Kodama (TripArts Music)。
- `tools/render_ja.py` は MIT ライセンスです。[tools/LICENSE](tools/LICENSE) を見てください。
- **著者は、この仕様の実装に対して特許の権利を主張しません。** 誰でも、費用も会員の資格もなしに実装できます（CC BY 4.0 は特許を扱わないので、別に書いています）。約束の全文と、貢献者にお願いする約束は [CONTRIBUTING.ja.md](CONTRIBUTING.ja.md) にあります。
- Internet-Draft として提出するときは、その提出に IETF Trust の条件（BCP 78、BCP 79）も付きます。著作権は著者に残るので、この版の CC BY 4.0 には影響しません。

### 意見

このリポジトリの issue にお寄せください。

### 謝辞

ESP-NOW は、802.11 の上に直接置いた、コネクションレスで低遅延のトランスポートが楽器にとって価値があることを示しました。ta-link はその経験の上に立っています。このようなトランスポートを、Bluetooth のように許諾の要る技術とは違い、オープンな条件で提供したいという思いが、この仕事の始まりです。このプロトコルは、AI のコーディングアシスタントの助けを借りて設計し、実装しました。
