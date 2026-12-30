import os
import joblib
import pandas as pd


class ClimateController:
    def __init__(
        self,
        model_path="climate_model.joblib",
        action_model_path="climate_action_model.joblib",
    ):
        self.model = None
        self.action_model = None

        if os.path.exists(model_path):
            try:
                self.model = joblib.load(model_path)
            except Exception as e:
                print(f"Ошибка загрузки регрессора: {e}")

        if os.path.exists(action_model_path):
            try:
                self.action_model = joblib.load(action_model_path)
            except Exception as e:
                print(f"Ошибка загрузки классификатора действий: {e}")

    def available(self) -> bool:
        return self.model is not None

    def has_classifier(self) -> bool:
        return self.action_model is not None

    def _features(self, outdoor, indoor, hour, heater_on, ac_on) -> pd.DataFrame:
        return pd.DataFrame([{
            "outdoor_temp": outdoor,
            "indoor_temp": indoor,
            "hour": hour,
            "heater_on": int(heater_on),
            "ac_on": int(ac_on),
        }])


    def predict_next_temp(self, outdoor, indoor, hour, heater_on, ac_on) -> float:
        if self.model is None:
            return (
                indoor
                + 0.12 * (outdoor - indoor)
                + (4.0 if heater_on else 0.0)
                - (5.0 if ac_on else 0.0)
            )
        features = self._features(outdoor, indoor, hour, heater_on, ac_on)
        return float(self.model.predict(features)[0])


    def _threshold_decision(self, target, indoor):
        diff = indoor - target
        if diff > 0.5:
            return (
                "ac",
                f"Сейчас {indoor:.1f}°C, что выше цели {target:.1f}°C. "
                f"Требуется охлаждение (пороговое правило).",
            )
        if diff < -0.5:
            return (
                "heater",
                f"Сейчас {indoor:.1f}°C, что ниже цели {target:.1f}°C. "
                f"Требуется нагрев (пороговое правило).",
            )
        return (
            "off",
            f"Текущая t° {indoor:.1f}°C соответствует цели {target:.1f}°C.",
        )


    def decide(self, target, outdoor, indoor, hour, heater_on, ac_on) -> dict:

        if self.action_model is not None:
            features = self._features(outdoor, indoor, hour, heater_on, ac_on)
            proba = self.action_model.predict_proba(features)[0]
            classes = self.action_model.classes_
            idx = int(proba.argmax())
            action = str(classes[idx])
            confidence = float(proba[idx])
            reason = (
                f"ML-классификатор выбрал «{action}» "
                f"(уверенность {confidence * 100:.0f}%). "
                f"T в помещении {indoor:.1f}°C, цель {target:.1f}°C."
            )
        else:
            action, reason = self._threshold_decision(target, indoor)
            confidence = 1.0

        if action == "heater":
            pred = self.predict_next_temp(outdoor, indoor, hour, True, False)
        elif action == "ac":
            pred = self.predict_next_temp(outdoor, indoor, hour, False, True)
        else:
            pred = self.predict_next_temp(outdoor, indoor, hour, False, False)

        return {
            "action": action,
            "predicted": pred,
            "confidence": confidence,
            "reason": reason,
        }


controller = None


def get_controller() -> ClimateController:
    global controller
    if controller is None:
        controller = ClimateController()
    return controller