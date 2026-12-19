FROM python:3.12-slim
RUN useradd --create-home --uid 1000 learner
WORKDIR /home/learner
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
USER learner
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY --chown=learner:learner portal.zip .
RUN python -m zipfile -e portal.zip .
CMD ["python","-m","portal.hosted"]
