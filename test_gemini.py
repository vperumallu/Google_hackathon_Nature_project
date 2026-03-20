import asyncio
import os
import sys
from aqi_service import get_city_aqi
from forecast_service import get_24h_forecast
from gemini_service import get_citizen_advice

# Ensure we can print UTF-8 characters on Windows console
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

async def main():
    try:
        aqi = get_city_aqi('hyderabad')
        print('AQI:', aqi)
        if 'lat' in aqi:
            forecast = get_24h_forecast(aqi['lat'], aqi['lon'])
            print('Forecast Keys:', forecast.keys())
            res = await get_citizen_advice(aqi, forecast, 'adult')
            print('RESULT:', res)
        else:
            print('no lat/lon')
    except Exception as e:
        print(f"Error in test_gemini.py: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(main())

