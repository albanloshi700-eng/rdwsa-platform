// The only value to edit when deploying: the address of your Render service (no trailing slash).
window.RDWSA_CONFIG = {
  API_BASE_URL: ["localhost", "127.0.0.1"].includes(location.hostname)
    ? "http://localhost:8000"
    : "https://YOUR-RENDER-SERVICE.onrender.com",
};
