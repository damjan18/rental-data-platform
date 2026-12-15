variable "region" {
  type    = string
  default = "eu-central-1"
}

variable "project" {
  type    = string
  default = "rental-data-platform"
}

variable "db_prefix" {
  type    = string
  default = "rentals"
}

variable "github_repo" {
  type        = string
  description = "Repository allowed to assume the pipeline role, as owner/name"
  default     = "damjan18/rental-data-platform"
}