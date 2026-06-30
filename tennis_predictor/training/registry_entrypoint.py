from tennis_predictor.training.model_registry import ModelRegistryService


def activate_model(training_run_id: int) -> bool:
    service = ModelRegistryService()
    return service.activate_model(training_run_id=training_run_id)


def get_active_model(model_name: str = "catboost_baseline"):
    service = ModelRegistryService()
    return service.resolve_active_model(model_name=model_name)
