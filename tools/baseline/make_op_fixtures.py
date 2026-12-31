"""Writes small models and ONNX Runtime's answers to testdata/ops/: NAME.onnx, NAME.in.t32, NAME.out.t32."""
from common import *
import onnx, onnxruntime as ort
from onnx import helper as h, numpy_helper as nh, TensorProto as T
OUT = os.path.join(ROOT, "testdata", "ops"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7); used = set()
R2 = np.float32(2 ** 0.5)

class G:
    def __init__(s): s.n, s.w, s.k = [], [], 0
    def c(s, a): s.k += 1; name = f"w{s.k}"; s.w.append(nh.from_array(np.asarray(a, np.float32), name)); return name
    def i(s, *a): s.k += 1; name = f"w{s.k}"; s.w.append(nh.from_array(np.asarray(a, np.int64), name)); return name
    def op(s, kind, *x, **a): s.k += 1; o = f"t{s.k}"; used.add(kind); s.n.append(h.make_node(kind, list(x), [o], name=f"{kind}_{s.k}", **a)); return o
    def r(s, *d): return s.c(rng.uniform(-1, 1, d))
    def conv(s, x, i, o, k, st=(1, 1), g=1, bias=True, **a):
        if "auto_pad" not in a: a["pads"] = [k[0] // 2, k[1] // 2] * 2
        w = s.r(o, i // g, *k); return s.op("Conv", x, w, *([s.r(o)] if bias else []), kernel_shape=k, strides=st, group=g, **a)
    def gelu(s, x):
        e = s.op("Add", s.op("Erf", s.op("Div", x, s.c(R2))), s.c(np.float32(1))); return s.op("Mul", s.op("Mul", x, e), s.c(np.float32(.5)))
    def bn(s, x, c): return s.op("BatchNormalization", x, s.r(c), s.r(c), s.r(c), s.c(rng.uniform(.2, 2, c)), epsilon=1e-5, momentum=.9)
    def save(s, name, out, shape, opset=11):
        g = h.make_graph(s.n, name, [h.make_tensor_value_info("x", T.FLOAT, shape)], [h.make_tensor_value_info(out, T.FLOAT, None)], s.w)
        m = h.make_model(g, opset_imports=[h.make_opsetid("", opset)], ir_version=8); b = m.SerializeToString()
        x = rng.uniform(-2, 2, shape).astype(np.float32); y = ort.InferenceSession(b, providers=["CPUExecutionProvider"]).run(None, {"x": x})[0]
        open(os.path.join(OUT, name + ".onnx"), "wb").write(b); write_t32(os.path.join(OUT, name + ".in.t32"), x); write_t32(os.path.join(OUT, name + ".out.t32"), y)

g = G(); g.save("conv_3x3_stride2_relu", g.op("Relu", g.conv("x", 3, 16, (3, 3), (2, 2))), [1, 3, 11, 14], 14)
g = G(); g.save("conv_3x3_odd_channels", g.conv("x", 5, 9, (3, 3)), [1, 5, 6, 7])
g = G(); g.save("conv_2x2_same_upper", g.op("Relu", g.conv("x", 16, 8, (2, 2), auto_pad="SAME_UPPER")), [1, 16, 5, 6], 14)
g = G(); g.save("conv_1x1", g.conv("x", 20, 40, (1, 1)), [1, 20, 5, 7])
g = G(); g.save("conv_grouped_5x5", g.conv("x", 12, 12, (5, 5), g=12), [1, 12, 7, 9])
g = G(); g.save("conv_grouped_stride21_gelu", g.gelu(g.bn(g.conv("x", 16, 16, (3, 3), (2, 1), g=16, bias=False), 16)), [1, 16, 6, 9])
g = G(); a = g.conv("x", 8, 8, (1, 1)); g.save("value_used_twice", g.op("Add", g.op("Relu", a), a), [1, 8, 4, 5])
g = G(); a = g.op("Add", g.conv("x", 8, 24, (1, 1), bias=False), g.r(1, 24, 1, 1)); g.save("conv_add_bias_gelu", g.gelu(g.op("Identity", a)), [1, 8, 4, 5])
g = G(); g.save("batch_norm_alone", g.bn("x", 6), [1, 6, 4, 5])
for kind in ("ReduceMean", "GlobalAveragePool"):
    g = G(); m = g.op(kind, "x", **(dict(axes=[2, 3], keepdims=1) if kind == "ReduceMean" else {}))
    s = g.op("HardSigmoid", g.conv(g.op("Relu", g.conv(m, 32, 8, (1, 1))), 8, 32, (1, 1)), alpha=1 / 6, beta=.5)
    g.save("squeeze_excite_" + kind.lower(), g.op("Mul", "x", s), [1, 32, 5, 9], 14)
g = G(); g.save("unary", g.op("Sigmoid", g.op("Div", g.op("Mul", g.op("Erf", "x"), g.c(np.float32(3))), g.c(np.float32(.7)))), [1, 8, 5, 5])
g = G(); g.save("max_pool_concat", g.op("Concat", g.op("MaxPool", "x", kernel_shape=[2, 2], strides=[1, 1], auto_pad="SAME_UPPER"), g.conv("x", 16, 16, (1, 1)), axis=1), [1, 16, 5, 6], 14)
g = G(); g.save("concat_odd_channels", g.op("Concat", g.conv("x", 6, 5, (1, 1)), "x", g.conv("x", 6, 3, (1, 1)), axis=1), [1, 6, 3, 4])
g = G(); j = g.op("Concat", g.conv("x", 6, 5, (1, 1)), "x", g.conv("x", 6, 16, (1, 1)), axis=1); g.save("concat_into_conv", g.op("Relu", g.conv(j, 27, 24, (3, 3), (2, 2))), [1, 6, 9, 17])
g = G(); e = g.c([]); a = g.conv("x", 8, 16, (3, 3), (2, 2)); up = g.op("Resize", a, e, g.c([1, 1, 2, 2]), mode="nearest", coordinate_transformation_mode="asymmetric", nearest_mode="floor")
g.save("resize_add", g.op("Add", up, g.conv("x", 8, 16, (1, 1))), [1, 8, 6, 8], 14)
g = G(); t = g.op("Relu", g.op("Add", g.op("ConvTranspose", "x", g.r(16, 16, 2, 2), kernel_shape=[2, 2], strides=[2, 2], pads=[0] * 4), g.r(1, 16, 1, 1)))
t = g.op("ConvTranspose", t, g.r(16, 1, 2, 2), kernel_shape=[2, 2], strides=[2, 2], pads=[0] * 4); g.save("detection_end", g.op("Sigmoid", g.op("Add", t, g.r(1, 1, 1, 1))), [1, 16, 4, 5], 14)
g = G(); a = g.op("AveragePool", "x", kernel_shape=[3, 2], strides=[3, 2], pads=[0] * 4, ceil_mode=0, count_include_pad=0); a = g.op("Squeeze", a, axes=[2])
a = g.op("Transpose", g.op("Transpose", a, perm=[0, 2, 1]), perm=[0, 2, 1])
def swish(a, c): b = g.bn(a, c); return g.op("Mul", g.op("HardSigmoid", b, alpha=1 / 6, beta=.5), b)
a = swish(g.op("Squeeze", g.conv(g.op("Unsqueeze", a, axes=[2]), 24, 24, (1, 5), g=24, bias=False), axes=[2]), 24)
a = swish(g.op("Squeeze", g.conv(g.op("Unsqueeze", a, axes=[2]), 24, 24, (1, 1), bias=False), axes=[2]), 24)
a = g.op("Transpose", a, perm=[0, 2, 1]); a = g.op("Identity", g.op("Add", g.op("MatMul", a, g.r(24, 12)), g.r(12)))
g.save("recognition_end", g.op("Softmax", g.op("Add", g.op("MatMul", a, g.r(12, 50)), g.r(50)), axis=2), [1, 24, 3, 16])
def swish1(g, x): return g.op("Mul", x, g.op("Sigmoid", x))
g = G(); a = swish1(g, g.bn(g.conv("x", 6, 12, (1, 1)), 12)); g.save("swish", g.op("Add", a, swish1(g, g.op("Relu", a))), [1, 6, 4, 5])
def norm(g, x, c):
    d = g.op("Sub", x, g.op("ReduceMean", x, axes=[-1])); v = g.op("ReduceMean", g.op("Pow", d, g.c(np.float32(2))), axes=[-1])
    return g.op("Add", g.op("Mul", g.op("Div", d, g.op("Sqrt", g.op("Add", v, g.c(np.float32(1e-5))))), g.r(c)), g.r(c))
def attend(g, x, c, heads):
    d = c // heads; q = g.op("Transpose", g.op("Reshape", g.op("Add", g.op("MatMul", x, g.r(c, 3 * c)), g.r(3 * c)), g.i(0, -1, 3, heads, d)), perm=[2, 0, 3, 1, 4])
    q, k, v = (g.op("Squeeze", g.op("Slice", q, g.i(n), g.i(n + 1), g.i(0), g.i(1)), axes=[0]) for n in range(3))
    q = g.op("Reshape", g.op("Mul", q, g.c([np.float32(d ** -.5)])), g.op("Shape", q)); s = g.op("Softmax", g.op("MatMul", q, g.op("Transpose", k, perm=[0, 1, 3, 2])), axis=3)
    a = g.op("Reshape", g.op("Transpose", g.op("MatMul", g.op("Identity", s), v), perm=[0, 2, 1, 3]), g.i(0, -1, c)); return g.op("Add", g.op("MatMul", a, g.r(c, c)), g.r(c))
for name, c, heads, w in (("attention_odd", 15, 3, 11), ("attention_whole", 32, 2, 37)):
    g = G(); a = swish1(g, g.conv("x", 8, c, (1, 1))); width = g.op("Squeeze", g.op("Slice", g.op("Shape", a), g.i(3), g.i(4), g.i(0), g.i(1)), axes=[0])
    t = g.op("Transpose", g.op("Reshape", a, g.op("Concat", g.op("Slice", g.op("Shape", a), g.i(0), g.i(2), g.i(0)), g.i(-1), axis=0)), perm=[0, 2, 1])
    t = g.op("Add", t, attend(g, norm(g, t, c), c, heads)); m = swish1(g, g.op("Add", g.op("MatMul", norm(g, t, c), g.r(c, 2 * c)), g.r(2 * c))); t = g.op("Add", t, g.op("Add", g.op("MatMul", m, g.r(2 * c, c)), g.r(c)))
    t = g.op("Reshape", norm(g, t, c), g.op("Concat", g.i(0), g.i(1), g.op("Unsqueeze", width, axes=[0]), g.i(c), axis=0)); t = g.op("Add", g.op("Transpose", t, perm=[0, 3, 1, 2]), a)
    g.save(name, g.op("Squeeze", t, axes=[2]), [1, 8, 1, w])
need = {n.op_type for k in ("tiny_det", "tiny_rec", "small_rec") for n in onnx.load(os.path.join(MODELS, k, "inference.onnx")).graph.node}
print("operations covered:", len(used & need), "of", len(need), "missing:", sorted(need - used)); print("bytes:", sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)))
