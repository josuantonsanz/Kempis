from imitatio.core.hashing import sha256_file, sha256_text


def test_sha256_file_known_vector(tmp_path):
    target = tmp_path / "abc.bin"
    target.write_bytes(b"abc")
    assert (
        sha256_file(target)
        == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


def test_sha256_text_matches_file(tmp_path):
    text = "Oportet, a1, a2\n"
    target = tmp_path / "text.txt"
    target.write_bytes(text.encode("utf-8"))
    assert sha256_text(text) == sha256_file(target)
