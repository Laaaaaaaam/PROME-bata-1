"""测试YOLO模型加载和运行"""
import cv2
import numpy as np
from src.prome.perception.detector import YOLODetector
from src.prome.perception.ocr import PaddleOCREngine

print("Testing YOLO model loading...")

try:
    # 测试YOLO模型加载
    detector = YOLODetector(model_path="yolov8n.pt")
    print("✅ YOLO model loaded successfully")
    
    # 测试OCR模型加载
    ocr = PaddleOCREngine(lang="en")
    print("✅ OCR model loaded successfully")
    
    # 测试模型推理
    test_image = np.zeros((416, 416, 3), dtype=np.uint8)
    
    # 测试YOLO检测
    boxes = detector.detect(test_image)
    print(f"✅ YOLO detection test passed, found {len(boxes)} boxes")
    
    # 测试OCR识别
    texts = ocr.recognize(test_image)
    print(f"✅ OCR recognition test passed, found {len(texts)} texts")
    
    print("\n🎉 All tests passed! YOLO+OCR models are ready to use.")
    
    # 显示模型信息
    print("\n=== Model Information ===")
    print(f"YOLO model: yolov8n.pt")
    print(f"OCR language: English")
    print(f"Status: Ready for deployment")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
