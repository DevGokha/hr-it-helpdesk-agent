FROM node:22-alpine AS ui
WORKDIR /ui
COPY package.json vite.config.mjs index.html style.css main.jsx ./
RUN npm install --no-audit --no-fund && npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py README.md ./
COPY HR.md IT.md policies/
COPY --from=ui /ui/dist dist
USER 1000
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
