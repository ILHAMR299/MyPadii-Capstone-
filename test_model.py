from services.gemini_prediction_service import generate_prediction_answer
from services.prediction_service import predict_image

IMAGE_PATH = "test_leaf.jpg"
prediction = predict_image(IMAGE_PATH)

print("Hasil prediksi:", prediction.label)
print(f"Confidence: {prediction.confidence:.2%}")
print("\nJawaban untuk pengguna:")
print("Menghubungi Gemini, tunggu sebentar...", flush=True)
print(generate_prediction_answer(prediction.label, prediction.confidence))
