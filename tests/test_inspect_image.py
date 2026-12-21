# -*- coding: utf-8 -*-
"""inspect_image.py 的最小单元测试（不依赖 ENVI / envipyengine）。"""
import importlib.util
import struct
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "inspect_image.py"


def load_module():
    spec = importlib.util.spec_from_file_location("inspect_image", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


inspect_image = load_module()


def test_parse_hdr_reads_scalars_and_multiline_block(tmp_path):
    hdr = tmp_path / "demo.hdr"
    hdr.write_text(
        "ENVI\n"
        "samples = 4\n"
        "lines = 3\n"
        "bands = 4\n"
        "data type = 4\n"
        "interleave = bsq\n"
        "wavelength = {\n"
        " 485.0, 555.0,\n"
        " 660.0, 830.0}\n"
        "description = QUAC result\n",
        encoding="utf-8",
    )
    parsed = inspect_image.parse_hdr(str(hdr))
    assert parsed["samples"] == "4"
    assert parsed["data type"] == "4"
    assert "485.0" in parsed["wavelength"]
    assert "830.0" in parsed["wavelength"]
    assert parsed["description"] == "QUAC result"


def test_infer_processing_stages():
    assert "NNDiffuse" in inspect_image.infer({"description": "NNDiffuse pansharp"}, None)
    assert "QUAC" in inspect_image.infer({"description": "QUAC output"}, None)
    assert "正射" in inspect_image.infer({"map info": "{UTM, 1, 1, 49, ...}"}, None)
    assert "辐射定标" in inspect_image.infer({"wavelength": "485", "rpc info": "{}"}, None)
    assert "原始 L1A" in inspect_image.infer({"rpc info": "{}"}, None)


def test_sample_pixels_statistics(tmp_path):
    hdr = {"samples": "1024", "lines": "4", "bands": "2",
           "data type": "4", "interleave": "bsq"}
    dat = tmp_path / "demo.dat"
    n = 1024 * 4 * 2
    dat.write_bytes(struct.pack("<" + "f" * n, *([100.5] * n)))
    stats = inspect_image.sample_pixels(str(dat), hdr)
    assert stats is not None
    assert stats["min"] == 100.5 and stats["max"] == 100.5
    assert stats["mean"] == 100.5
    assert stats["bands"] == 2
    assert stats["整数像素"] is False


def test_cli_tiff_with_rpb_xml(tmp_path, monkeypatch, capsys):
    tif = tmp_path / "GF2_PMS1_E110.0_N23.0_20240101-MSS1.tiff"
    tif.write_bytes(b"fake")
    (tmp_path / "GF2_PMS1_E110.0_N23.0_20240101-MSS1.rpb").write_text("rpc", encoding="utf-8")
    (tmp_path / "GF2_PMS1_E110.0_N23.0_20240101-MSS1.xml").write_text("<xml/>", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["inspect_image.py", str(tif)])
    inspect_image.main()
    out = capsys.readouterr().out
    assert "L1A" in out
