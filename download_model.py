
from huggingface_hub import snapshot_download

model_path = snapshot_download(
    repo_id="Huyt/rice-leaf-disease-efficientnet-b0",
    local_dir="models/rice-efficientnet"
)

print("Model berhasil diunduh!")
print("Lokasi:", model_path)
