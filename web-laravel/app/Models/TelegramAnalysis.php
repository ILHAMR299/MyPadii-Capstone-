<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class TelegramAnalysis extends Model
{
    protected $fillable = [
        'telegram_chat_id',
        'telegram_user_id',
        'telegram_username',
        'telegram_first_name',
        'disease_label',
        'report_text',
    ];
}
