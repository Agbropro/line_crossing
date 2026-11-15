import yaml

def load_yaml(path: str):
    try:
        with open(path) as f:
            data = yaml.safe_load(f)
    except FileNotFoundError:
        data = {}
    except yaml.YAMLError as e:
        print(f"[ERROR] Invalid YAML: {e}")
    return data