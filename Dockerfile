FROM python:3.9-slim-bullseye

# Set variabel environment untuk Python agar tidak buffer output dan untuk path
ENV PYTHONUNBUFFERED 1
ENV PYTHONPATH /app

# Set direktori kerja di dalam container
WORKDIR /app

# Buat user non-root untuk keamanan
RUN groupadd -r appgroup --gid=1001 && useradd --no-log-init -r -g appgroup --uid=1001 appuser

# Salin file requirements terlebih dahulu untuk memanfaatkan Docker cache
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir --compile -r requirements.txt

# Salin seluruh kode aplikasi ke direktori kerja
COPY . .

# Salin entrypoint, perbaiki formatnya, dan buat executable
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN sed -i 's/\r$//' /usr/local/bin/entrypoint.sh && chmod +x /usr/local/bin/entrypoint.sh

# Buat direktori yang diperlukan dan atur izin
RUN mkdir -p /app/uploads/temp /app/instance && \
    chown -R appuser:appgroup /app/uploads /app/instance /app

# Ganti ke user non-root
USER appuser

# Expose port yang digunakan oleh Gunicorn
EXPOSE 5000

# Gunakan entrypoint script untuk memulai container
# CMD default akan menjalankan server web
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["web"]