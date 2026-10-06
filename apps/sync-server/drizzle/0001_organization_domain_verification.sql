ALTER TABLE "organizations" ADD COLUMN "domain_verification_token" text;--> statement-breakpoint
ALTER TABLE "organizations" ADD COLUMN "domain_verified_at" timestamp with time zone;