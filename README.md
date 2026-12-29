# Taiwan AQI - Home Assistant 自訂整合

這個 Home Assistant 的自訂整合可以讓你監控台灣各地的空氣品質資料，並提供即時的 AQI（空氣品質指標）數據。此整合會從台灣的各個監測站擷取資料，並且為每個空氣品質指標（如 PM2.5、PM10、O3、NO2、SO2、CO 以及 AQI）建立獨立的感測器實體。另外也提供空氣品質預報與沙塵預報。

## 功能
- 擷取中華民國環境部各監測站的空氣品質資料。
- 提供以下獨立的感測器實體：
  - AQI（空氣品質指數）
  - PM2.5（細懸浮微粒）
  - PM10（懸浮微粒）
  - O3（臭氧）
  - NO2（二氧化氮）
  - SO2（二氧化硫）
  - CO（一氧化碳）
- 空氣品質預報：測站所在空品區今天到大後天的 AQI 預報值（`aqf_p_01`）。
- 沙塵預報：最新一則沙塵公告（`sandst_p_01`）。
- 即時資料每 30 分鐘、預報每小時更新一次。
- 顯示額外屬性（如測站名稱和上次更新時間），提供更好的上下文資訊。

## 安裝

### Marketplace / HACS
1. 在 Marketplace 選「從連結新增」（HACS 則是自訂儲存庫，類型選 Integration），輸入 `https://github.com/othree/HATaiwanAQI`。
2. 安裝 **Taiwan AQI** 後重啟 Home Assistant。

### 手動安裝
1. 下載此專案，並將 `taiwan_aqi` 資料夾放置到 Home Assistant 的 `custom_components` 資料夾中。
2. 重啟 Home Assistant。

### 設定
1. 在 Home Assistant 中，導航至 **設定** > **設備與服務** > **新增整合**。
2. 搜尋 **Taiwan AQI**，並按照螢幕上的指示進行設定。
3. 你需要提供：
   - **API 金鑰**：存取空氣品質資料的 API 金鑰。
   - **監測站**：選擇你想要監控的台灣空氣品質監測站。

### 更換測站
在整合頁面的項目選單選「重新設定」，選擇新的測站即可，API 金鑰留空會沿用原本的。原測站的感測器會被移除。

## 使用方式
- 安裝完成後，你將會看到各個空氣品質指標的感測器實體。

## 貢獻
歡迎 fork 此專案、提交問題、並建立 pull requests。任何貢獻都十分歡迎！

## 授權
此專案採用 MIT 授權條款。

---

# Taiwan AQI - Home Assistant Integration

This custom integration for [Home Assistant](https://www.home-assistant.io/) allows you to monitor air quality from various stations in Taiwan. It fetches real-time AQI (Air Quality Index) data and provides individual sensor entities for key air quality indicators such as PM2.5, PM10, O3, NO2, SO2, CO, and AQI. It also provides air quality and dust forecasts.

## Features
- Fetches air quality data for selected stations across Taiwan.
- Provides separate sensor entities for:
  - AQI (Air Quality Index)
  - PM2.5 (Fine Particulate Matter)
  - PM10 (Particulate Matter)
  - O3 (Ozone)
  - NO2 (Nitrogen Dioxide)
  - SO2 (Sulfur Dioxide)
  - CO (Carbon Monoxide)
- Air quality forecast: AQI for today and the next three days in the station's forecast area (`aqf_p_01`).
- Dust forecast: the latest dust bulletin (`sandst_p_01`).
- Observations update every 30 minutes, forecasts every hour.
- Displays additional attributes such as the station name and last update time for better context.

## Installation

### Marketplace / HACS
1. Choose **Add from link** in Marketplace (or add a custom repository of type Integration in HACS) and enter `https://github.com/othree/HATaiwanAQI`.
2. Install **Taiwan AQI**, then restart Home Assistant.

### Manual Installation
1. Download the repository and place the `taiwan_aqi` folder inside your Home Assistant `custom_components` directory.
2. Restart Home Assistant.

### Configuration
1. In Home Assistant, navigate to **Configuration** > **Devices & Services** > **Add Integration**.
2. Search for **Taiwan AQI** and follow the on-screen instructions.
3. You will need to provide:
   - **API Key**: An API key to access the air quality data.
   - **Monitoring Station**: Select your preferred air quality monitoring station in Taiwan.

### Changing the station
Choose **Reconfigure** in the entry's menu on the integration page and pick another station. Leave the API key empty to keep the current one. Sensors of the previous station are removed.

## Usage
- After installation, you will see sensor entities created for each air quality indicator.

## Contributions
Feel free to fork this project, submit issues, and create pull requests. Contributions are welcome!

## License
This project is licensed under the MIT License.
