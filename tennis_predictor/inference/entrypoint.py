from tennis_predictor.inference.service import PreMatchInferenceService


def run_prematch_inference(match_id: int):
    service = PreMatchInferenceService()
    return service.predict_for_match(match_id)
