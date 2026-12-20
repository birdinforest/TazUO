"""Send only each review pair to the UO nodes on the configured Windows ComfyUI host."""

import json
import time
from pathlib import Path

import requests
from uo_semantic import MODEL, digest, read, save


class ComfyJudge:
    def __init__(self, dest, url):
        self.dest = dest
        self.url = url
        self.version = None
        self.model = {"name": MODEL}
        self.http = requests.Session()
        self.http.trust_env = False

    def api(self, method, path, **kw):
        r = self.http.request(
            method, self.url + path, timeout=(8, 60), allow_redirects=False, **kw
        )
        if r.status_code != 200:
            raise RuntimeError(f"ComfyUI {path}: {r.status_code} {r.text[:300]}")
        return r.json()

    def submit(self, key, source, name, target=None, component=False):
        prefix = key + ("-inspect" if target else "-describe")
        files = [source] + ([target] if target else [])
        signature = [digest(Path(f).read_bytes()) for f in files] + [
            name,
            component,
            MODEL,
        ]
        if target:
            signature.append("color-contour-v1")
        cache = self.dest / (prefix + "-result.json")
        if cache.exists() and (saved := read(cache))["signature"] == signature:
            record = saved["record"]
        else:
            inputs = {"item_name": name}
            graph = {}
            for idx, path in enumerate(files):
                data = Path(path).read_bytes()
                filename = "uo_vlm_" + digest(data)[:24] + ".png"
                info = self.api(
                    "POST",
                    "/upload/image",
                    files={"image": (filename, data, "image/png")},
                )
                k = str(idx + 1)
                graph[k] = {
                    "class_type": "LoadImage",
                    "inputs": {"image": info["name"]},
                }
                port = "candidate" if idx else "original"
                inputs[port] = [k, 0]
                inputs[port + "_mask"] = [k, 1]
            if target:
                inputs["component"] = component
            else:
                inputs["base_prompt"] = name
            graph["3"] = {
                "class_type": "UOLocalSemantic" if target else "UOLocalDescribe",
                "inputs": inputs,
            }
            save(self.dest / (prefix + "-workflow.json"), graph)
            pid = self.api("POST", "/prompt", json={"prompt": graph})["prompt_id"]
            for _ in range(480):
                entry = self.api("GET", "/history/" + pid).get(pid)
                if entry:
                    if entry["status"]["status_str"] != "success":
                        raise RuntimeError(str(entry["status"])[:700])
                    record = json.loads(entry["outputs"]["3"]["uo_review"][0])
                    save(
                        cache,
                        {"signature": signature, "prompt_id": pid, "record": record},
                    )
                    break
                time.sleep(1)
            else:
                raise TimeoutError(pid)
        self.version = record["ollama"]
        self.model = record["model"]
        for role, answer in record["responses"].items():
            save(self.dest / f"{key}-{role}.json", answer)
        return record["result"]

    def describe(self, key, source, name):
        return self.submit(key, source, name)

    def compare(self, code, name, source, target, group=False):
        record = self.submit(code, source, name, target, group)
        return {
            **record,
            "original": digest(source.read_bytes()),
            "candidate": digest(target.read_bytes()),
        }
