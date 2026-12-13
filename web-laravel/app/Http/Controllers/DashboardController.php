<?php

namespace App\Http\Controllers;

use App\Models\TelegramAnalysis;
use Illuminate\Http\JsonResponse;
use Illuminate\View\View;

class DashboardController extends Controller
{
    public function index(): View
    {
        [$analysisRecords, $stats] = $this->dashboardSnapshot();

        return view('welcome', compact('analysisRecords', 'stats'));
    }

    public function data(): JsonResponse
    {
        [$records, $stats] = $this->dashboardSnapshot();

        return response()
            ->json(['records' => $records, 'stats' => $stats])
            ->header('Cache-Control', 'no-store, private');
    }

    /** @return array{0: \Illuminate\Support\Collection, 1: array<string, int>} */
    private function dashboardSnapshot(): array
    {
        $records = TelegramAnalysis::query()->latest()->get();
        $today = now('Asia/Jakarta')->toDateString();

        $analysisRecords = $records->map(function (TelegramAnalysis $record): array {
            $createdAt = $record->created_at->timezone('Asia/Jakarta');
            $sender = $record->telegram_username
                ? '@'.$record->telegram_username
                : ($record->telegram_first_name ?: 'Pengguna Telegram');

            return [
                'id' => $record->id,
                'label' => $record->disease_label,
                'user' => $sender,
                'date' => $createdAt->format('d/m/Y'),
                'time' => $createdAt->format('H:i'),
                'report_text' => $record->report_text,
            ];
        })->values();

        $stats = [
            'total' => $records->count(),
            'today' => $records->filter(
                fn (TelegramAnalysis $record): bool => $record->created_at
                    ->timezone('Asia/Jakarta')
                    ->toDateString() === $today,
            )->count(),
            'telegram_users' => $records->pluck('telegram_user_id')->filter()->unique()->count(),
            'disease_types' => $records->pluck('disease_label')->unique()->count(),
        ];

        return [$analysisRecords, $stats];
    }
}
