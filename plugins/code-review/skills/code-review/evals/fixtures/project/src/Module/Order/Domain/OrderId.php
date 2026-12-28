<?php

declare(strict_types=1);

namespace App\Module\Order\Domain;

final readonly class OrderId
{
    public function __construct(public string $value)
    {
    }
}
