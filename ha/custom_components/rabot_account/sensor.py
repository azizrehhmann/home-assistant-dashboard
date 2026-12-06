from __future__ import annotations

from dataclasses import dataclass, field

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import RabotConfigEntry
from .const import CONF_CONTRACT_ID, DOMAIN

EUR, MONEY = "EUR", SensorDeviceClass.MONETARY


@dataclass(frozen=True, kw_only=True)
class RabotSensorDescription(SensorEntityDescription):
    # attribute name -> key in the calc.compute() dict; the entity name is chosen so the entity_id becomes sensor.rabot_<key>
    attrs: dict[str, str] = field(default_factory=dict)


SENSORS = (
    RabotSensorDescription(key="meter_reading", name="Meter reading", native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
                           device_class=SensorDeviceClass.ENERGY, state_class=SensorStateClass.TOTAL_INCREASING,
                           attrs={"reading_date": "reading_date", "recent_readings": "recent_readings"}),
    RabotSensorDescription(key="daily_consumption", name="Daily consumption", native_unit_of_measurement="kWh/d",
                           attrs={"period_start": "period_start", "period_end": "period_end"}),
    RabotSensorDescription(key="working_price", name="Working price", native_unit_of_measurement="ct/kWh", attrs={"exchange_price": "exchange_price"}),
    RabotSensorDescription(key="base_fee", name="Base fee", native_unit_of_measurement="EUR/month"),
    RabotSensorDescription(key="abschlag", name="Abschlag", native_unit_of_measurement=EUR, device_class=MONEY, attrs={"month": "abschlag_month"}),
    RabotSensorDescription(key="month_cost_to_date", name="Month cost to date", native_unit_of_measurement=EUR, device_class=MONEY),
    RabotSensorDescription(key="month_cost_forecast", name="Month cost forecast", native_unit_of_measurement=EUR, device_class=MONEY,
                           attrs={"forecast_kwh": "forecast_kwh", "monthly_history": "monthly_history"}),
    RabotSensorDescription(key="pending_settlement", name="Pending settlement", native_unit_of_measurement=EUR, device_class=MONEY,
                           attrs={"months": "pending_months", "current_month_expected_delta": "current_month_expected_delta"}),
    RabotSensorDescription(key="open_balance", name="Open balance", native_unit_of_measurement=EUR, device_class=MONEY,
                           attrs={"overdue_invoices": "overdue_invoices"}),
    RabotSensorDescription(key="paid_this_year", name="Paid this year", native_unit_of_measurement=EUR, device_class=MONEY),
    RabotSensorDescription(key="last_invoice", name="Last invoice", native_unit_of_measurement=EUR, device_class=MONEY,
                           attrs={"sent_date": "sent_date", "invoice_type": "invoice_type", "status": "status"}),
    RabotSensorDescription(key="recommended_abschlag", name="Recommended Abschlag", native_unit_of_measurement=EUR, device_class=MONEY),
)


async def async_setup_entry(hass: HomeAssistant, entry: RabotConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities(RabotSensor(entry, d) for d in SENSORS)


class RabotSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    entity_description: RabotSensorDescription

    def __init__(self, entry: RabotConfigEntry, description: RabotSensorDescription) -> None:
        super().__init__(entry.runtime_data)
        self.entity_description = description
        cid = entry.data[CONF_CONTRACT_ID]
        self._attr_unique_id = f"{cid}_{description.key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, cid)}, name="Rabot", manufacturer="Rabot Energy", model=entry.data.get("tariff_type"))

    @property
    def native_value(self):
        return self.coordinator.data.get(self.entity_description.key)

    @property
    def extra_state_attributes(self):
        d = self.coordinator.data
        return {a: d[k] for a, k in self.entity_description.attrs.items() if d.get(k) is not None} or None
