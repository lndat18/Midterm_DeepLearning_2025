import os
import csv
import shutil
import hashlib
import pandas as pd


def get_file_hash(file_path):
    """Tính toán MD5 hash cho nội dung file."""
    hasher = hashlib.md5()
    with open(file_path, 'rb') as f:
        buf = f.read()
        hasher.update(buf)
    return hasher.hexdigest()


def remove_duplicates_in_folder(folder_path):
    """Duyệt qua tất cả các file trong folder và xóa các file có nội dung trùng lặp."""
    hashes = {}
    for root, _, files in os.walk(folder_path):
        for file in files:
            file_path = os.path.join(root, file)
            file_hash = get_file_hash(file_path)
            if file_hash in hashes:
                print(f"Duplicate found and removed: {file_path}")
                os.remove(file_path)
            else:
                hashes[file_hash] = file_path


def remove_duplicates_in_dataset(root_folder):
    """
    Duyệt qua toàn bộ cấu trúc thư mục của dataset.
    Giả sử cấu trúc: root/fruit/train|valid|test/images và labels
    """
    for fruit in os.listdir(root_folder):
        fruit_path = os.path.join(root_folder, fruit)
        if os.path.isdir(fruit_path):
            # Duyệt qua các phân chia: train, valid, test
            for split in os.listdir(fruit_path):
                split_path = os.path.join(fruit_path, split)
                if os.path.isdir(split_path):
                    # Xử lý thư mục images
                    images_path = os.path.join(split_path, "images")
                    if os.path.isdir(images_path):
                        print(f"Processing images in: {images_path}")
                        remove_duplicates_in_folder(images_path)
                    # Xử lý thư mục labels
                    labels_path = os.path.join(split_path, "labels")
                    if os.path.isdir(labels_path):
                        print(f"Processing labels in: {labels_path}")
                        remove_duplicates_in_folder(labels_path)


def generate_qa(label_path, fruit_name):
    """
    Sinh ra 2 câu hỏi và câu trả lời từ file label:
      - Câu hỏi đếm số lượng đối tượng với câu trả lời dạng sequence.
      - Câu hỏi nhận dạng trái cây với câu trả lời dạng sequence.
    """
    with open(label_path, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]
    num_objs = len(lines)
    
    # Câu hỏi và câu trả lời về số lượng
    question_count = f"Trong ảnh này có bao nhiêu {fruit_name}?"
    answer_count = f"Trong ảnh có tổng cộng {num_objs} quả {fruit_name}."
    
    # Câu hỏi và câu trả lời nhận dạng trái cây
    question_recog = "Trái cây trong ảnh này là gì?"
    answer_recog = f"Trong ảnh, trái cây được hiển thị là {fruit_name}."
    
    return [(question_count, answer_count), (question_recog, answer_recog)]


def process_subset(root_dir, subset):
    """
    Duyệt qua các thư mục của trái cây và xử lý file label cho một subset (train hoặc valid).
    Trả về danh sách các dòng dữ liệu với cột: image, question, answer.
    """
    fruits = ["apple", "avocado", "blueberry", "cherry", "kiwi", 
              "mango", "orange", "rockmelon", "strawberry"]
    
    rows = []
    for fruit in fruits:
        labels_dir = os.path.join(root_dir, fruit, subset, "labels")
        images_dir = os.path.join(root_dir, fruit, subset, "images")
        
        if not os.path.exists(labels_dir):
            print(f"Không tìm thấy thư mục labels cho {fruit}/{subset}.")
            continue
        if not os.path.exists(images_dir):
            print(f"Không tìm thấy thư mục images cho {fruit}/{subset}.")
            continue
        
        for file in os.listdir(labels_dir):
            if file.endswith(".txt"):
                label_path = os.path.join(labels_dir, file)
                
                # Giả sử file ảnh có cùng tên với file label, chuyển đuôi thành .jpg
                base_name = os.path.splitext(file)[0]
                image_file = base_name + ".jpg"
                image_path = os.path.join(images_dir, image_file)
                if not os.path.exists(image_path):
                    # Nếu không tồn tại .jpg, thử .png
                    image_file = base_name + ".png"
                    image_path = os.path.join(images_dir, image_file)
                if not os.path.exists(image_path):
                    print(f"Không tìm thấy ảnh cho label {label_path}")
                    continue
                
                qa_pairs = generate_qa(label_path, fruit)
                for question, answer in qa_pairs:
                    rows.append([image_path, question, answer])
    return rows


def save_csv(rows, output_csv):
    """
    Lưu danh sách rows ra file CSV với header: image, question, answer.
    """
    header = ["image", "question", "answer"]
    with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"Đã tạo file CSV: {output_csv}")


def copy_images_from_csv(csv_file, dest_folder):
    """
    Đọc file CSV và copy các ảnh được liệt kê trong cột 'image' sang dest_folder.
    """
    with open(csv_file, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            image_path = row['image']  # Đường dẫn ảnh từ file CSV
            if os.path.exists(image_path):
                # Lấy tên file ảnh
                filename = os.path.basename(image_path)
                dest_path = os.path.join(dest_folder, filename)
                # Nếu file đã tồn tại, có thể bỏ qua hoặc đổi tên (ở đây ta copy đè)
                try:
                    shutil.copy(image_path, dest_path)
                    print(f"Copied {image_path} -> {dest_path}")
                except Exception as e:
                    print(f"Error copying {image_path}: {e}")
            else:
                print(f"Image file not found: {image_path}")


def remove_prefix_from_csv(input_csv):
    fruits = ["apple", "avocado", "blueberry", "cherry", "kiwi", 
              "mango", "orange", "rockmelon", "strawberry"]
    # Đọc dữ liệu từ file CSV
    with open(input_csv, 'r', encoding='utf8') as f:
        reader = csv.reader(f)
        header = next(reader)  # Lấy header
        rows = []
        for row in reader:
            img = row[0]
            for fruit in fruits:
                prefix = f"data\\{fruit}\\valid\\images\\"
                if img.startswith(prefix):
                    img = img[len(prefix):]  # Loại bỏ tiền tố tương ứng
                    break
            row[0] = img
            rows.append(row)
    
    # Ghi đè lại dữ liệu đã xử lý lên file CSV
    with open(input_csv, 'w', encoding='utf8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)  # Ghi lại header
        writer.writerows(rows)   # Ghi các dòng dữ liệu đã xử lý
            

if __name__ == "__main__":
    # remove_duplicates_in_dataset('data')

    # # Đường dẫn đến folder dữ liệu nằm trong Midterm
    # root_data_dir = os.path.join("data")
    
    # # Xử lý bộ train
    # train_rows = process_subset(root_data_dir, "train")
    # output_csv_train = os.path.join("qa_dataset_train.csv")
    # save_csv(train_rows, output_csv_train)
    
    # # Xử lý bộ valid
    # valid_rows = process_subset(root_data_dir, "valid")
    # output_csv_valid = os.path.join("qa_dataset_valid.csv")
    # save_csv(valid_rows, output_csv_valid)

    # # Các file CSV chứa dữ liệu QA của train và valid
    # csv_files = ["qa_dataset_train.csv", "qa_dataset_valid.csv"]
    # # Folder đích để lưu tất cả ảnh, nằm cùng cấp với src và data (Midterm/images)
    # dest_folder = os.path.join("images")
    
    # # Tạo folder đích nếu chưa tồn tại
    # if not os.path.exists(dest_folder):
    #     os.makedirs(dest_folder)
    #     print(f"Tạo folder: {dest_folder}")
    
    # # Duyệt qua từng file CSV và copy ảnh
    # for csv_file in csv_files:
    #     if os.path.exists(csv_file):
    #         print(f"Đang xử lý {csv_file} ...")
    #         copy_images_from_csv(csv_file, dest_folder)
    #     else:
    #         print(f"CSV file not found: {csv_file}")

    # Xử lý cho bộ train
    data = '..\data\qa_dataset_valid.csv'
    remove_prefix_from_csv(data)
    pass
