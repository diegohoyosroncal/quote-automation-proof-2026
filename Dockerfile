FROM python:3.12-slim
WORKDIR /app
COPY motor.py self_service.py entitlements.py ./
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8765
USER 65532:65532
EXPOSE 8765
CMD ["python", "self_service.py"]
