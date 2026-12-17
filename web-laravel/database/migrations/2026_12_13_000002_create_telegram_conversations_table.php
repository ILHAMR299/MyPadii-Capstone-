<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('telegram_conversations', function (Blueprint $table) {
            $table->id();
            $table->unsignedBigInteger('telegram_user_id')->index();
            $table->string('role', 10);
            $table->longText('content');
            $table->timestamps();
            $table->index(['telegram_user_id', 'id'], 'telegram_conversations_user_id_id_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('telegram_conversations');
    }
};
