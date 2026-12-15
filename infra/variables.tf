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

variable "github_sub_prefix" {
  type        = string
  description = "Default OIDC subject prefix of the repository (Settings > Actions > OIDC)"
  default     = "repo:damjan18@93800820/rental-data-platform@1491510079"
}