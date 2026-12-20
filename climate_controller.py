import os
import joblib
import pandas as pd


class ClimateController:
    def __init__(self, model_path="climate_model.joblib"):
        self.model = None
        if os.path.exists(model_path):
            try:
                self.model = joblib.load(model_path)
            except Exception as e:
                print(f"Ошибка загрузки модели: {e}")

    def available(self):
        return self.model is not None
    #Предсказать t° через час при данных состояниях приборов для тестирования#
    def predict_next_temp(self, outdoor, indoor, hour, heater_on, ac_on):
        if self.model is None:
            return indoor + 0.12 * (outdoor - indoor) + (4.0 if heater_on else 0.0) - (5.0 if ac_on else 0.0)

        features = pd.DataFrame([{
            "outdoor_temp": outdoor,
            "indoor_temp": indoor,
            "hour": hour,
            "heater_on": int(heater_on),
            "ac_on": int(ac_on)
        }])

        return float(self.model.predict(features)[0])

    def decide(self, target, outdoor, indoor, hour, heater_on, ac_on):

        diff = indoor - target

        if diff > 0.5:
            action = "ac"
            reason = f"Сейчас {indoor:.1f}°C, что выше цели {target:.1f}°C. Требуется охлаждение."
            pred = self.predict_next_temp(outdoor, indoor, hour, False, True)

        elif diff < -0.5:
            action = "heater"
            reason = f"Сейчас {indoor:.1f}°C, что ниже цели {target:.1f}°C. Требуется нагрев."
            pred = self.predict_next_temp(outdoor, indoor, hour, True, False)

        else:
            action = "off"
            reason = f"Текущая t° {indoor:.1f}°C соответствует цели {target:.1f}°C."
            pred = self.predict_next_temp(outdoor, indoor, hour, False, False)

        return {
            "action": action,
            "predicted": pred,
            "reason": reason,
        }


controller = None


def get_controller():
    global controller
    if controller is None:
        controller = ClimateController()
    return controller
