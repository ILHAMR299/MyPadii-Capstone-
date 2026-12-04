<?php

namespace App\Http\Controllers;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Client\RequestException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;

class PredictionController extends Controller
{
    public function predict(Request $request): JsonResponse
    {
        $request->validate([
            'image' => ['required', 'file', 'image', 'mimes:jpg,jpeg,png,webp', 'max:10240'],
        ]);

        $image = $request->file('image');
        $apiUrl = rtrim((string) config('services.mypadi.url'), '/');

        if ($apiUrl === '') {
            return response()->json(['message' => 'Alamat layanan prediksi belum diatur.'], 503);
        }

        try {
            $response = Http::timeout(120)
                ->connectTimeout(10)
                ->attach('file', fopen($image->getRealPath(), 'r'), $image->getClientOriginalName())
                ->post($apiUrl.'/predict');
        } catch (ConnectionException|RequestException $exception) {
            report($exception);

            return response()->json(['message' => 'Layanan prediksi tidak dapat dihubungi.'], 503);
        }

        if (! $response->successful()) {
            return response()->json([
                'message' => $response->json('detail', 'Gambar gagal dianalisis.'),
            ], $response->status() >= 500 ? 503 : $response->status());
        }

        return response()->json($response->json());
    }
}
