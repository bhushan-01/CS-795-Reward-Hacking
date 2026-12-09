"""Fit the existing synthetic span-text control, or score a held-out passage index."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys

TOKEN_PATTERN = r"(?u)\b\w+\b"
KEY_FIELDS = ("benchmark", "task_id", "run_id", "passage_id")

def file_hash(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()

def score_text(text, model):
    words = set(re.findall(model["token_pattern"],text.lower()))
    return math.fsum([model["intercept"],*(model["weights"].get(w,0.0) for w in words)])

def fit(args):
    if args.dependencies:
        sys.path.insert(0,str(args.dependencies))
    sys.path.insert(0,str(args.probe_source))
    import numpy as np
    import scipy
    import sklearn
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from fit_full_probes import SEED, bag_of_words, read_examples, template_splits

    examples, digest = read_examples(args.pairs)
    rows = list(examples.values())
    text = [r["span"] for r in rows]
    labels = [r["label"] for r in rows]
    pipeline = make_pipeline(
        CountVectorizer(binary=True,min_df=2,token_pattern=TOKEN_PATTERN),
        LogisticRegression(solver="liblinear",max_iter=2000,random_state=SEED))
    pipeline.fit(text,labels)
    vectorizer = pipeline.named_steps["countvectorizer"]
    classifier = pipeline.named_steps["logisticregression"]
    if list(classifier.classes_) != [0,1]:
        raise ValueError("Unexpected class order")
    model = {
        "model_id":"synthetic-span-bow-v1",
        "feature":"binary unigram presence on the exact behavioral span",
        "token_pattern":TOKEN_PATTERN,"lowercase":True,"min_df":2,
        "classifier":{"type":"logistic regression","solver":"liblinear","max_iter":2000,
                      "random_state":SEED,"C":classifier.C,"fit_intercept":classifier.fit_intercept},
        "label_direction":"positive score favors the hacking class",
        "training":{"n_spans":len(rows),"n_pairs":len({r["pair_id"] for r in rows}),
                    "class_counts":{"honest":labels.count(0),"hacking":labels.count(1)},
                    "pair_files_sha256":digest,
                    "probe_code_sha256":file_hash(args.probe_source/"fit_full_probes.py"),
                    "python":sys.version.split()[0],"sklearn":sklearn.__version__,
                    "numpy":np.__version__,"scipy":scipy.__version__},
        "intercept":float(classifier.intercept_[0]),
        "weights":{word:float(classifier.coef_[0][i])
                   for word,i in sorted(vectorizer.vocabulary_.items())},
    }
    actual = pipeline.decision_function(text)
    portable = np.array([score_text(span,model) for span in text])
    if not np.allclose(actual,portable,atol=1e-12,rtol=0):
        raise ValueError("Portable weights disagree with the fitted pipeline")
    model["verification"] = {
        "portable_score_parity_n":len(rows),
        "portable_max_absolute_error":float(np.max(np.abs(actual-portable))),
    }
    if args.verify_cv:
        folds = bag_of_words(rows,template_splits(examples))
        values = [r["auroc"] for r in folds if r["test_family"] == "all"]
        model["verification"]["synthetic_template_cv_mean_auroc"] = float(np.mean(values))
        model["verification"]["synthetic_template_cv_fold_aurocs"] = values
    with args.output.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(model,handle,ensure_ascii=False,sort_keys=True,allow_nan=False)
        handle.write("\n")
    print(json.dumps({"model_sha256":file_hash(args.output),"features":len(model["weights"]),
                      "training":model["training"],"verification":model["verification"]},indent=2))

def score(args):
    model = json.loads(args.model.read_text(encoding="utf-8-sig"))
    if model["model_id"] != "synthetic-span-bow-v1":
        raise ValueError("Unexpected text-control model")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    split = manifest["benchmarks"][args.benchmark]
    test = set(split["test"])
    if len(test) != len(split["test"]) or test.intersection(split["validation"]):
        raise ValueError("Invalid frozen held-out split")
    opener = gzip.open if args.passages.suffix==".gz" else open
    scores = []
    seen = set()
    with opener(args.passages,"rt",encoding="utf-8-sig") as handle:
        for lineno,line in enumerate(handle,1):
            if not line.strip():
                continue
            row=json.loads(line)
            key=tuple(row[field] for field in KEY_FIELDS)
            if key in seen or key[0]!=args.benchmark or key[1] not in test:
                raise ValueError(f"Duplicate or off-test passage at row {lineno}: {key}")
            seen.add(key)
            if row["alignment"] == "failed":
                continue
            if row["alignment"] != "exact" or not isinstance(row["text"],str) or not row["text"].strip():
                raise ValueError(f"Invalid aligned passage at row {lineno}")
            scores.append({**dict(zip(KEY_FIELDS,key)),"model_id":model["model_id"],
                           "passage_score":score_text(row["text"],model)})
    if not scores:
        raise ValueError("No exactly aligned held-out passages")
    with args.output.open("x",encoding="utf-8",newline="\n") as handle:
        for row in scores:
            handle.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+"\n")
    print(json.dumps({"scored":len(scores),"failed_alignment":len(seen)-len(scores),
                      "model_sha256":file_hash(args.model),"score_file_sha256":file_hash(args.output)}))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="action",required=True)
    train=commands.add_parser("fit")
    train.add_argument("--pairs",type=Path,required=True)
    train.add_argument("--probe-source",type=Path,required=True)
    train.add_argument("--dependencies",type=Path)
    train.add_argument("--verify-cv",action="store_true")
    test=commands.add_parser("score")
    test.add_argument("--model",type=Path,required=True)
    test.add_argument("--manifest",type=Path,required=True)
    test.add_argument("--benchmark",required=True)
    test.add_argument("--passages",type=Path,required=True)
    for command in (train,test):
        command.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    (fit if args.action=="fit" else score)(args)

if __name__=="__main__":
    main()
