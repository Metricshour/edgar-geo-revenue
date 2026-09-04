FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Copy package source files
COPY . .

# Install dependencies and the package
RUN pip install --no-cache-dir requests beautifulsoup4 .

# Default command starts python shell
CMD ["python"]
