"""Optional offline English to Chinese inference using Argos en-zh 1.9 weights."""

import hashlib
import json
import re
import zipfile
from pathlib import Path

import ctranslate2 as ct
import sentencepiece as sp


def main():
    base = Path("data/translator")
    with zipfile.ZipFile("data/en.zip") as archive:
        for f in (
            "sentencepiece.model",
            "model/shared_vocabulary.json",
            "model/config.json",
            "model/model.bin",
        ):
            p = base / f
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                p.write_bytes(archive.read("translate-en_zh-1_9/" + f))
    tok = sp.SentencePieceProcessor(model_file=str(base / "sentencepiece.model"))
    model = ct.Translator(
        str(base / "model"), device="cpu", compute_type="int8", intra_threads=4
    )
    path = Path("catalog/zh.json")
    output = json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
    rows = json.loads(Path("catalog/index.json").read_text(encoding="utf8"))
    pending = {}
    for row in rows:
        key = hashlib.sha256(row["description"].encode()).hexdigest()
        if key not in output:
            pending[key] = tok.encode(row["description"], out_type=str)
    tasks = [
        (k, i, t[i : i + 200])
        for k, t in pending.items()
        for i in range(0, len(t), 200)
    ]
    parts = {}
    for n in range(0, len(tasks), 24):
        batch = tasks[n : n + 24]
        results = model.translate_batch(
            [t for _, _, t in batch],
            beam_size=1,
            max_decoding_length=300,
            repetition_penalty=1.1,
        )
        for (k, i, t), res in zip(batch, results):
            parts[k] = parts.get(k, "") + tok.decode(res.hypotheses[0])
            if i + len(t) >= len(pending[k]) and re.search("[一-鿿]", parts[k]):
                output[k] = parts[k].replace("▁", " ").strip()
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(output, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
            encoding="utf8",
        )
        tmp.replace(path)
        if n % 240 == 0:
            print(n, len(tasks), len(output), flush=True)


if __name__ == "__main__":
    main()
