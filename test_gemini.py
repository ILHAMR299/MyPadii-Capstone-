from services.gemini_prediction_service import generate_prediction_answer

print(
    generate_prediction_answer(
        "Healthy",
        0.9,
        user_question="Halo, perkenalkan dirimu sebagai MyPadi AI.",
    )
)
