from flask import Flask, render_template
import flask
from markupsafe import escape

import softfloat as sf
import softposit as sp

app = Flask(__name__)

@app.route("/")
def posits_v_floats():
    return render_template("yapsesh.html")

@app.route("/playground/float", methods=['GET', 'POST'])
def float_play():
    if flask.request.method == 'GET':
        return render_template("float_playground.html", bits=[(i, False) for i in range(16)], nan=False, infinity=False, zero=True, subnormal=True, sign="+", exp=0, number=0)

    f = sf.float16(0)
    bits = ""
    for i in range(16):
        if f"bit-{i}" in flask.request.form:
            if flask.request.form[f"bit-{i}"] == "on":
                bits += "1"
            else:
                bits += "0"
        else:
            bits += "0"
    
    e = list(map(lambda t: (t[0], t[1] == "1"), enumerate(bits)))

    f.fromBits(int(bits, 2))

    sign = "+"
    if bits[0] == "1":
        sign = "-"
    
    exp_unbiased = int(bits[1:6], 2)

    
    if exp_unbiased == 0:
        exp = -14
        frac = int(bits[6:], 2) / 2**10
        return render_template("float_playground.html", bits=e, nan=False, infinity=False, zero=(frac==0), subnormal=True, sign=sign, exp=exp, frac=frac, number=float(f))
    if exp_unbiased == 31:
        frac = int(bits[6:], 2) / 2**10
        inf = int(bits[6:], 2) == 0
        return render_template("float_playground.html", bits=e, nan=(not inf), infinity=inf, zero=False, subnormal=False, sign=sign, number=float(f))
    
    exp = exp_unbiased - 15
    frac = 1 + int(bits[6:], 2) / 2**10

    return render_template("float_playground.html", bits=e, nan=False, infinity=False, zero=False, subnormal=False, sign=sign, exp=exp, frac=frac, number=float(f))

@app.route("/playground/posit", methods=['GET', 'POST'])
def posit_play():
    SIGN = 0
    REGIME = 1
    EXPONENT = 2
    FRACTION = 3

    if flask.request.method == 'GET':
        bits = [(i, False, REGIME) for i in range(16)]
        bits[0] = (0, False, SIGN)
        return render_template("posit_playground.html", bits=bits, nan=False, infinity=False, zero=True, subnormal=True, sign="+", exp=0, number=0)
    
    bits: list[int] = []
    for i in range(16):
        if f"bit-{i}" in flask.request.form:
            if flask.request.form[f"bit-{i}"] == "on":
                bits.append(1)
            else:
                bits.append(0)
        else:
            bits.append(0)
    
    bits_raw = [b for b in bits]

    bits_p = "".join(map(str, bits))

    p = sp.posit16(0)
    p.fromBits(int(bits_p, 2))

    bits_f = [None for _ in range(16)]
    bits_f[0] = (0, bits[0] == 1, SIGN)

    sign = "+"

    if bits[0] == 1:
        for i, b in list(enumerate(bits))[1:]:
            bits[i] = 1 - b
        
        sign = "-"

        trail = bits[1:]

        for i, b in enumerate(trail[::-1], start=1):
            if b + 1 == 2:
                bits[16 - i] = 0
            else:
                bits[16 - i] = 1
                break

    regime_bit = bits[1]
    bits_f[1] = (1, bits_raw[1] == 1, REGIME)
    regime_end = 1

    for i in range(2, 17):
        regime_end += 1
        if i == 16:
            break
        bits_f[i] = (i, bits_raw[i] == 1, REGIME)
        if bits[i] != regime_bit:
            break
    
    fraction = ""
    frac_bits = 0

    if regime_end <= 14:
        frac_bits = 16 - regime_end - 2
        bits_f[regime_end + 1] = (regime_end + 1, bits_raw[regime_end + 1] == 1, EXPONENT)
        for i in range(regime_end + 2, 16):
            fraction += str(bits[i])
            bits_f[i] = (i, bits_raw[i] == 1, FRACTION)
    
    if sum(bits) == 0:
        return render_template("posit_playground.html", bits=bits_f, infinity=False, zero=True, sign=sign)
    elif sum(bits[1:]) == 0 and bits[0] == 1:
        return render_template("posit_playground.html", bits=bits_f, infinity=True, sign=sign)

    reg = regime_end - 2
    if regime_bit == 0:
        reg = -1 - reg

    exp = 0 if regime_end >= 15 else bits[regime_end + 1]
    frac = 0 if fraction == "" else int(fraction, 2)

    frac = 1 + frac / (2 ** frac_bits)

    return render_template("posit_playground.html", bits=bits_f, zero=False, infinity=False, sign=sign, reg=reg, exp=exp, frac=frac, number=p)
