import os

base_dir = "./app/data/symbols/nasdaq/by_category"
count = 0
all_txt_paths = []

for a in os.listdir(base_dir):
    a_path = os.path.join(base_dir, a)
    if not os.path.isdir(a_path):
        continue
    for a1 in os.listdir(a_path):
        a1_path = os.path.join(a_path, a1)
        if not os.path.isdir(a1_path):
            continue
        all_txt = os.path.join(a1_path, "all.txt")
        if os.path.isfile(all_txt):
            count += 1
            all_txt_paths.append(all_txt)

print(f"Total a1-level all.txt files: {count}")
for path in all_txt_paths:
    print(path)
