import os
import hashlib
import json

folder_path = "../test_files"

def calculate_sha256(file_path):
	sha256 = hashlib.sha256()
	with open(file_path, "rb") as file:
		while True:
			chunk = file.read(4096)
			if not chunk:
				break
			sha256.update(chunk)
	return sha256.hexdigest()

hashes = {}

for filename in os.listdir(folder_path):
	file_path = os.path.join(folder_path, filename)

	if os.path.isfile(file_path):
		file_hash = calculate_sha256(file_path)
		hashes[filename] = file_hash
		print(f"{filename} : {file_hash}")

with open("hashes.json", "w") as json_file:
	json.dump(hashes, json_file, indent=4)

