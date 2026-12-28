<?php

declare(strict_types=1);

namespace App\Module\Billing\Domain\Event;

final readonly class RefundIssued
{
    public function __construct(
        public string $orderId,
        public int $amountInCents,
        public string $currency,
    ) {
    }
}
