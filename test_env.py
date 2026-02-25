import torch
print(f"Torch version: {torch.__version__}")
try:
    import torch_geometric
    print(f"PyG version: {torch_geometric.__version__}")
except ImportError:
    print("PyG not installed")
print("Import successful")
