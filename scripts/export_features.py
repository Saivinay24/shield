"""Turn the first five layers of facebook/wav2vec2-xls-r-300m into one small ONNX file.

uv run --with torch --with transformers --with onnx --with onnxscript python scripts/export_features.py scratch_dir
"""
import sys
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
import torch
from onnx import TensorProto, helper, numpy_helper
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import AutoModel

LAYER = 5
REVISION = "1a640f32ac3e39899438a2931f9924c02f080a54"
OUT = Path(__file__).resolve().parents[1] / "models"


class Features(torch.nn.Module):
    def __init__(self):
        super().__init__()
        m = AutoModel.from_pretrained("facebook/wav2vec2-xls-r-300m", revision=REVISION, attn_implementation="eager").eval()
        m.encoder.layers = m.encoder.layers[:LAYER]
        m.encoder.layer_norm = torch.nn.Identity()
        self.m = m

    def forward(self, audio):
        h = self.m(audio).last_hidden_state[0]
        return torch.cat([h.mean(0), h.std(0)])


def halve(model):
    """Store what is still 32-bit as 16-bit, so the file fits in a normal git repository."""
    g, casts = model.graph, []
    for t in g.initializer:
        if t.data_type == TensorProto.FLOAT and np.prod(t.dims) > 10_000:
            small = numpy_helper.from_array(numpy_helper.to_array(t).astype(np.float16), t.name + "_16")
            casts.append(helper.make_node("Cast", [small.name], [t.name], to=TensorProto.FLOAT))
            t.CopyFrom(small)
    for i, c in enumerate(casts):
        g.node.insert(i, c)
    return model


def main():
    """The full-size file goes to a scratch folder given on the command line."""
    big = Path(sys.argv[1]) / "features_fp32.onnx"
    net = Features().eval()
    torch.onnx.export(net, (torch.randn(1, 48000),), str(big), input_names=["audio"], output_names=["features"],
                      dynamic_axes={"audio": {1: "samples"}}, opset_version=17, dynamo=False)
    OUT.mkdir(exist_ok=True)
    small = OUT / "features.onnx"
    quantize_dynamic(big, small, weight_type=QuantType.QInt8, op_types_to_quantize=["MatMul"])
    onnx.save(halve(onnx.load(small)), small)
    net.eval()  # the exporter switches dropout back on
    with torch.no_grad():
        for n in (24000, 64000):
            x = torch.randn(1, n)
            got = ort.InferenceSession(str(small), providers=["CPUExecutionProvider"]).run(None, {"audio": x.numpy()})[0]
            print(n, round(small.stat().st_size / 1e6), "MB, correlation", np.corrcoef(got, net(x).numpy())[0, 1])


if __name__ == "__main__":
    main()
