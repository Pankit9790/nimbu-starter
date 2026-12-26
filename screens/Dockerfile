FROM python:3.12-slim

WORKDIR /screens

RUN pip install --no-cache-dir streamlit==1.69.0 requests==2.34.2

COPY app.py .

# Do not run as the all-powerful root user.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", \
     "--theme.base=light", "--theme.primaryColor=#F5C400", "--browser.gatherUsageStats=false"]
