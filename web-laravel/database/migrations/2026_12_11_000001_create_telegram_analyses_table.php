<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('telegram_analyses', function (Blueprint $table) {
            $table->id();
            $table->bigInteger('telegram_chat_id')->nullable()->index();
            $table->unsignedBigInteger('telegram_user_id')->nullable()->index();
            $table->string('telegram_username', 64)->nullable();
            $table->string('telegram_first_name', 100)->nullable();
            $table->string('disease_label', 191)->index();
            $table->longText('report_text');
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('telegram_analyses');
    }
};
