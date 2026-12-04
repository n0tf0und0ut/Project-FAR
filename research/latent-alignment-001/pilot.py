"""Development-only factual activation transfer pilot; not confirmatory evidence."""
import argparse
import hashlib
import json
import random
from pathlib import Path
import torch


def fit(a, b):
    a, b = a.double(), b.double()
    if a.ndim != 2 or b.ndim != 2 or len(a) != len(b) or len(a) < 2:
        raise ValueError('paired nontrivial matrices required')
    if not torch.isfinite(a).all() or not torch.isfinite(b).all():
        raise ValueError('nonfinite activation')
    ma, mb = a.mean(0), b.mean(0)
    x, y = a - ma, b - mb
    nx, ny = x.norm(), y.norm()
    if min(nx, ny) <= 0:
        raise ValueError('degenerate map')
    u, _, vh = torch.linalg.svd(x.T @ y, full_matrices=False)
    return ma, mb, u @ vh, ny / nx


def apply(z, m):
    ma, mb, r, s = m
    return (z.double() - ma) @ r * s + mb


def replace(output, pos, value):
    h = output[0] if isinstance(output, tuple) else output
    h = h.clone()
    if value.numel() != h.shape[-1] or not 0 <= pos < h.shape[1]:
        raise ValueError('invalid patch shape or position')
    h[0, pos] = value.to(h)
    return (h, *output[1:]) if isinstance(output, tuple) else h


def selftest():
    torch.set_num_threads(1)
    torch.manual_seed(41)
    a = torch.randn(128, 12, dtype=torch.float64)
    q, _ = torch.linalg.qr(torch.randn(12, 12, dtype=torch.float64))
    b = a @ q * 1.7 + 3
    m = fit(a[:80], b[:80])
    error = float((apply(a[80:], m) - b[80:]).abs().max())
    assert error < 1e-10
    # Real forward hook on a small torch module; patch only one position.
    layer = torch.nn.Identity()
    x = torch.randn(1, 4, 12)
    v = torch.randn(12)
    handle = layer.register_forward_hook(lambda _, __, out: replace(out, 1, v))
    try:
        y = layer(x)
        assert torch.equal(y[0, 1], v) and torch.equal(y[0, 0], x[0, 0]) and torch.equal(y[0, 2:], x[0, 2:])
        assert not torch.equal(x[0, 1], v)
    finally:
        handle.remove()
    assert torch.equal(layer(x), x)
    assert replace((x, 'cache'), 1, v)[1] == 'cache'
    for bad in [torch.zeros_like(a), a * float('nan')]:
        try:
            fit(bad, b)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid map accepted')
    # Rectangular map and dimensionality checks.
    c = a[:, :6]
    assert apply(a[80:], fit(a[:80], c[:80])).shape == (48, 6)
    return {'status': 'PASS', 'heldout_alignment_max_error': error, 'hook_isolation': True, 'tuple_output': True, 'rectangular_shape': True, 'degenerate_and_nonfinite_rejected': True}


class Model:
    def __init__(self, path, layer):
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.net = AutoModelForCausalLM.from_pretrained(path, local_files_only=True).eval()
        self.layer = self.net.model.layers[layer]  # supported decoder layout only

    def ids(self, text):
        return self.tok.encode(text, add_special_tokens=False)

    def prompt(self, row):
        p, full = self.ids(row['prefix']), self.ids(row['prefix'] + row['suffix'])
        if not p or full[:len(p)] != p or len(full) <= len(p):
            raise ValueError('unstable subject token boundary or empty suffix')
        return torch.tensor([full]), len(p)-1

    @torch.inference_mode()
    def run(self, row, patch=None):
        ids, pos = self.prompt(row)
        captured = []
        def hook(_, __, out):
            h = out[0] if isinstance(out, tuple) else out
            captured.append(h[0, pos].detach().double().clone())
            if patch is not None:
                return replace(out, pos, patch)
        handle = self.layer.register_forward_hook(hook)
        try:
            logits = self.net(input_ids=ids, use_cache=False).logits[0, -1]
        finally:
            handle.remove()
        if len(captured) != 1:
            raise RuntimeError('unexpected hook count')
        return captured[0], int(logits.argmax())

    def target(self, row):
        text = row['prefix'] + row['suffix']
        p, full = self.ids(text), self.ids(text + row['answer'])
        if full[:len(p)] != p or len(full) != len(p)+1:
            raise ValueError('development pilot requires one stable answer token')
        return full[-1]


def pilot(args):
    torch.set_num_threads(args.threads)
    rows = json.loads(Path(args.data).read_text())
    if not isinstance(rows, list) or not all(set(r) == {'subject','prefix','suffix','answer','split'} for r in rows):
        raise ValueError('invalid data schema')
    if len({r['subject'] for r in rows}) != len(rows) or any(r['split'] not in ('train','test') for r in rows):
        raise ValueError('subjects must be unique and splits declared')
    train, test = ([r for r in rows if r['split'] == split] for split in ('train','test'))
    if len(train) < 2 or len(test) < 2 or len({r['suffix'] for r in rows}) != 1 or len({r['answer'] for r in test}) != len(test):
        raise ValueError('need same relation, >=2 subjects per split, distinct held-out answers')
    a, b = Model(args.donor, args.donor_layer), Model(args.recipient, args.recipient_layer)
    states = [(a.run(r), b.run(r)) for r in rows]
    lookup = dict(zip([r['subject'] for r in rows], states))
    pairs = [lookup[r['subject']] for r in train]
    x, y = (torch.stack([p[k][0] for p in pairs]) for k in (0,1))
    m = fit(x,y)
    # Deterministic nonidentity cyclic pairing (negative control).
    shuffled = fit(x, y.roll(1,0))
    records = []
    for i, donor in enumerate(test):
        recipient = test[(i+1) % len(test)]
        (za, pa), (zb, pb) = lookup[donor['subject']]
        zr, pr = lookup[recipient['subject']][1]
        target = b.target(donor)
        predictions = {'native':pr, 'cross':b.run(recipient,apply(za,m))[1], 'self':b.run(recipient,zb)[1], 'shuffled':b.run(recipient,apply(za,shuffled))[1]}
        records.append({'donor':donor['subject'],'recipient':recipient['subject'],'target_token':target,'donor_native_correct':pa==a.target(donor),'recipient_knows_donor':pb==target,'recipient_native_correct':pr==b.target(recipient),'predictions':predictions,'success':{k:v==target for k,v in predictions.items()}})
    return {'status':'DEVELOPMENT_ONLY','data_sha256':hashlib.sha256(Path(args.data).read_bytes()).hexdigest(),'model_paths':[args.donor,args.recipient],'layers':[args.donor_layer,args.recipient_layer],'train':len(train),'test':len(test),'counts':{k:sum(r['success'][k] for r in records) for k in records[0]['success']},'records':records}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--selftest',action='store_true')
    p.add_argument('--donor'); p.add_argument('--recipient'); p.add_argument('--data')
    p.add_argument('--donor-layer',type=int,default=0); p.add_argument('--recipient-layer',type=int,default=0)
    p.add_argument('--threads',type=int,default=1)
    args=p.parse_args()
    if args.selftest:
        result=selftest()
    elif all([args.donor,args.recipient,args.data]):
        result=pilot(args)
    else:
        p.error('use --selftest or supply both local model paths and a dataset')
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
