<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('telegram_analyses', function (Blueprint $table) {
            $table->decimal('confidence_score', 6, 5)->nullable()->after('disease_label');
            $table->string('status', 32)->default('completed')->after('confidence_score');
        });
    }

    public function down(): void
    {
        Schema::table('telegram_analyses', function (Blueprint $table) {
            $table->dropColumn(['confidence_score', 'status']);
        });
    }
};
