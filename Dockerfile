FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV PORT=8099
EXPOSE 8099
CMD ["python", "server.py"]
