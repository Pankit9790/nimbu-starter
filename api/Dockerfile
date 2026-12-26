FROM python:3.12-slim

WORKDIR /app

# Copy only the list of packages first. Docker can then skip the slow
# install step when only our own code has changed.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Do not run as the all-powerful root user.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "app:app"]
