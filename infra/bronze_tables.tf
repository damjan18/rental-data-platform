locals {
  # column order must match the CSV header
  csv_tables = {
    owners              = ["owner_id", "unit_count", "package", "joined_at", "neighborhood"]
    units               = ["unit_id", "owner_id", "neighborhood", "unit_type", "bedrooms", "max_guests", "beach_distance_m", "sea_view", "has_parking", "price_low", "price_high", "listed_since"]
    contracts           = ["contract_id", "unit_id", "owner_id", "package", "fee_pct", "includes_cleaning", "valid_from", "valid_to"]
    owner_blocks        = ["unit_id", "start_date", "end_date"]
    cleanings           = ["cleaning_id", "unit_id", "reservation_id", "cleaning_date", "cleaning_type", "cleaner_id", "duration_min", "cost", "guest_charge"]
    maintenance_tickets = ["ticket_id", "unit_id", "reservation_id", "category", "opened_at", "resolved_at", "cost", "paid_by"]
    reviews             = ["review_id", "reservation_id", "channel", "submitted_on", "overall", "cleanliness", "location", "value"]
  }
}

resource "aws_glue_catalog_table" "bronze_csv" {
  for_each      = local.csv_tables
  name          = each.key
  database_name = aws_glue_catalog_database.layers["bronze"].name
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    "classification"         = "csv"
    "skip.header.line.count" = "1"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.lake.bucket}/bronze/${each.key}/"
    input_format  = "org.apache.hadoop.mapred.TextInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.serde2.OpenCSVSerde"
      parameters = {
        "separatorChar" = ","
        "quoteChar"     = "\""
      }
    }

    # bronze keeps raw values; types are cast in silver
    dynamic "columns" {
      for_each = each.value
      content {
        name = columns.value
        type = "string"
      }
    }
  }
}

resource "aws_glue_catalog_table" "booking_events" {
  name          = "booking_events"
  database_name = aws_glue_catalog_database.layers["bronze"].name
  table_type    = "EXTERNAL_TABLE"

  # partition projection: Athena derives partitions from the path, no crawler or MSCK REPAIR needed
  parameters = {
    "classification"                         = "json"
    "projection.enabled"                     = "true"
    "projection.received_date.type"          = "date"
    "projection.received_date.format"        = "yyyy-MM-dd"
    "projection.received_date.range"         = "2023-01-01,NOW"
    "projection.received_date.interval"      = "1"
    "projection.received_date.interval.unit" = "DAYS"
    "storage.location.template"              = "s3://${aws_s3_bucket.lake.bucket}/bronze/booking_events/received_date=$${received_date}/"
  }

  partition_keys {
    name = "received_date"
    type = "date"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.lake.bucket}/bronze/booking_events/"
    input_format  = "org.apache.hadoop.mapred.TextInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat"

    ser_de_info {
      serialization_library = "org.openx.data.jsonserde.JsonSerDe"
    }

    columns {
      name = "event_id"
      type = "string"
    }
    columns {
      name = "event_type"
      type = "string"
    }
    columns {
      name = "event_ts"
      type = "string"
    }
    columns {
      name = "reservation_id"
      type = "string"
    }
    columns {
      name = "channel"
      type = "string"
    }
    columns {
      name = "unit_id"
      type = "string"
    }
    columns {
      name = "check_in"
      type = "string"
    }
    columns {
      name = "check_out"
      type = "string"
    }
    columns {
      name = "adults"
      type = "int"
    }
    columns {
      name = "children"
      type = "int"
    }
    columns {
      name = "guest"
      type = "struct<guest_id:string,email:string,country:string>"
    }
    columns {
      name = "pricing"
      type = "struct<currency:string,gross_amount:double,commission_amount:double,tourist_tax:double>"
    }
    columns {
      name = "cancellation_policy"
      type = "string"
    }
  }
}