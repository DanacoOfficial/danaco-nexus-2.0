CREATE TABLE "sync_accounts" (
	"user_id" uuid PRIMARY KEY NOT NULL,
	"store_birthday" text NOT NULL,
	"version" bigint DEFAULT 0 NOT NULL,
	"keystore_key_encrypted" "bytea" NOT NULL,
	"created_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
CREATE TABLE "sync_entities" (
	"user_id" uuid NOT NULL,
	"id" text NOT NULL,
	"data_type_id" integer NOT NULL,
	"version" bigint NOT NULL,
	"parent_id" text,
	"name" text DEFAULT '' NOT NULL,
	"server_tag" text,
	"client_tag_hash" text,
	"originator_cache_guid" text,
	"originator_client_item_id" text,
	"ctime" bigint,
	"mtime" bigint,
	"deleted" boolean DEFAULT false NOT NULL,
	"folder" boolean DEFAULT false NOT NULL,
	"permanent" boolean DEFAULT false NOT NULL,
	"encrypted" boolean DEFAULT false NOT NULL,
	"specifics" "bytea" NOT NULL,
	"unique_position" "bytea",
	"collaboration" "bytea",
	CONSTRAINT "sync_entities_user_id_id_pk" PRIMARY KEY("user_id","id")
);
--> statement-breakpoint
ALTER TABLE "sync_accounts" ADD CONSTRAINT "sync_accounts_user_id_users_id_fk" FOREIGN KEY ("user_id") REFERENCES "public"."users"("id") ON DELETE cascade ON UPDATE no action;--> statement-breakpoint
ALTER TABLE "sync_entities" ADD CONSTRAINT "sync_entities_user_id_users_id_fk" FOREIGN KEY ("user_id") REFERENCES "public"."users"("id") ON DELETE cascade ON UPDATE no action;--> statement-breakpoint
CREATE INDEX "sync_entities_user_type_version" ON "sync_entities" USING btree ("user_id","data_type_id","version");