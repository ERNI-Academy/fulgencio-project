variable "resource_group_name" {
  description = "Nombre del grupo de recursos de Azure"
  type        = string
  default     = "fulgencio-rg"
}

variable "location" {
  description = "Región de Azure donde se desplegarán los recursos"
  type        = string
  default     = "West Europe"
}

variable "project_name" {
  description = "Nombre del proyecto (usado para nombrar recursos)"
  type        = string
  default     = "fulgencio"
}

variable "acr_name" {
  description = "Nombre del Azure Container Registry (debe ser único globalmente, solo minúsculas y números)"
  type        = string
  default     = "fulgencioacr"
}

variable "tags" {
  description = "Tags para los recursos de Azure"
  type        = map(string)
  default = {
    Environment = "production"
    Project     = "fulgencio"
  }
}

# Backend variables
variable "backend_min_replicas" {
  description = "Número mínimo de réplicas del backend"
  type        = number
  default     = 1
}

variable "backend_max_replicas" {
  description = "Número máximo de réplicas del backend"
  type        = number
  default     = 3
}

variable "backend_cpu" {
  description = "CPU asignada al contenedor backend (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0)"
  type        = number
  default     = 0.5
}

variable "backend_memory" {
  description = "Memoria asignada al contenedor backend (0.5Gi, 1.0Gi, 1.5Gi, 2.0Gi, 2.5Gi, 3.0Gi, 3.5Gi, 4.0Gi)"
  type        = string
  default     = "1.0Gi"
}

# Frontend variables
variable "frontend_min_replicas" {
  description = "Número mínimo de réplicas del frontend"
  type        = number
  default     = 1
}

variable "frontend_max_replicas" {
  description = "Número máximo de réplicas del frontend"
  type        = number
  default     = 3
}

variable "frontend_cpu" {
  description = "CPU asignada al contenedor frontend"
  type        = number
  default     = 0.5
}

variable "frontend_memory" {
  description = "Memoria asignada al contenedor frontend"
  type        = string
  default     = "1.0Gi"
}

variable "cors_origins" {
  description = "Orígenes permitidos para CORS"
  type        = string
  default     = "https://fulgencio-frontend.*.azurecontainerapps.io"
}

# Imagen / caricaturas (LiteLLM image alias)
variable "litellm_image_model" {
  description = "Nombre del modelo de imagen configurado en LiteLLM"
  type        = string
  default     = "gpt-image-2"
}

variable "litellm_image_api_base" {
  description = "URL base HTTPS del LiteLLM Gateway para la API de imágenes"
  type        = string
  default     = ""

  validation {
    condition     = var.litellm_image_api_base == "" || can(regex("^https://", var.litellm_image_api_base))
    error_message = "litellm_image_api_base debe ser una URL HTTPS."
  }
}

variable "litellm_image_api_key" {
  description = "Virtual key de LiteLLM autorizada para el modelo de imagen"
  type        = string
  sensitive   = true
  default     = ""

  validation {
    condition     = length(trimspace(var.litellm_image_api_key)) > 0
    error_message = "litellm_image_api_key no puede estar vacía."
  }
}

variable "image_generation_prompt" {
  description = "Prompt para generación de caricaturas"
  type        = string
  default     = "Make an exaggerated caricature of the person appearing in this photo in a line drawing style. I want the details to be as minimalist as possible while preserving the exaggerated proportions. I want the teeth to appear as a single piece, meaning that the separation between the teeth should not be visible. Avoid grey colors, all lines must be black. The background should be white and empty, with no additional elements or distractions. The final image should be a clean and simple line drawing that captures the essence of the caricature in a minimalist way. This picture will be drawn by a robot arm so the lines should be connected together avoiding unnecessary gaps."
}

# Firebase (backend: status, robot_action, etc.)
variable "firebase_database_url" {
  description = "URL de Firebase Realtime Database para el backend"
  type        = string
  default     = ""
}

variable "firebase_service_account_json" {
  description = "JSON del service account de Firebase Admin SDK para backend"
  type        = string
  sensitive   = true
  default     = ""
}

# PostgreSQL (backend: users y caricatura)
variable "database_url" {
  description = "URL de conexión a PostgreSQL para users y caricaturas"
  type        = string
  sensitive   = true
  default     = ""
}

variable "postgres_connect_timeout_seconds" {
  description = "Timeout (segundos) para conectar a PostgreSQL desde backend"
  type        = number
  default     = 60
}

variable "postgres_connect_retry_attempts" {
  description = "Número de reintentos de conexión PostgreSQL en errores transitorios"
  type        = number
  default     = 5
}

variable "postgres_connect_retry_base_seconds" {
  description = "Base de backoff (segundos) para reintentos de conexión PostgreSQL"
  type        = string
  default     = "1.0"
}

variable "postgres_connect_max_total_seconds" {
  description = "Tiempo total máximo (segundos) destinado a reintentos de conexión PostgreSQL"
  type        = string
  default     = "45"
}

# Tags de imagen para forzar nueva revisión en cada deploy (evita reinicio manual)
variable "backend_image_tag" {
  description = "Tag de la imagen backend (usar github.sha en CI para que Container Apps detecte cambios)"
  type        = string
  default     = "latest"
}

variable "frontend_image_tag" {
  description = "Tag de la imagen frontend (usar github.sha en CI para que Container Apps detecte cambios)"
  type        = string
  default     = "latest"
}


variable "robot_api_key" {
  description = "Clave compartida con la Raspberry para la API del robot"
  type        = string
  sensitive   = true
  validation {
    condition     = length(trimspace(var.robot_api_key)) >= 32
    error_message = "robot_api_key debe tener al menos 32 caracteres."
  }
}
